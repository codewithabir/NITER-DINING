"""
Dynamic QR Token Generation & Atomic Verification Service.
Implements:
- 256-bit cryptographically secure opaque tokens (no PII)
- SHA-256 hash lookup + Fernet encrypted temporary redisplay
- Single active token per request
- Row-level InnoDB locking (SELECT ... FOR UPDATE) inside @transaction.atomic
- Full verification attempt logging (success & failures)
"""
import base64
from datetime import datetime, timedelta
from io import BytesIO

import qrcode
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.audit.services import get_client_ip, log_audit_event
from apps.core.crypto import decrypt_token, encrypt_token, generate_opaque_token, hash_token
from apps.core.models import DiningSettings
from apps.meals.models import MealRecord, MealRequest

from .models import MealToken, MealVerificationLog


def compute_token_expiry(meal_date, meal_type) -> datetime:
    """Compute timezone-aware expiry based on the meal's service end time + grace period."""
    settings_obj = DiningSettings.get_solo()
    naive_end = datetime.combine(meal_date, meal_type.service_end_time)
    aware_end = timezone.make_aware(naive_end, timezone.get_current_timezone())
    return aware_end + timedelta(minutes=settings_obj.qr_grace_minutes_after)


def compute_token_valid_from(meal_date, meal_type) -> datetime:
    """Earliest moment a token may be scanned: service start time minus the 'before' grace period."""
    settings_obj = DiningSettings.get_solo()
    naive_start = datetime.combine(meal_date, meal_type.service_start_time)
    aware_start = timezone.make_aware(naive_start, timezone.get_current_timezone())
    return aware_start - timedelta(minutes=settings_obj.qr_grace_minutes_before)


def generate_qr_data_uri(raw_token: str) -> str:
    """Render an opaque token as a PNG base64 data URI using Python's qrcode library."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=3,
    )
    qr.add_data(raw_token)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f3d3e", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


@transaction.atomic
def revoke_active_tokens(meal_request: MealRequest) -> int:
    """Revoke any currently active token for a meal request."""
    return MealToken.objects.filter(
        meal_request=meal_request, status=MealToken.Status.ACTIVE
    ).update(
        status=MealToken.Status.REVOKED,
        active_request_id=None,
        encrypted_token=None,
    )


@transaction.atomic
def issue_token_for_request(
    meal_request: MealRequest,
    issued_by,
    request=None,
) -> MealToken:
    """
    Revoke any previous active token and issue a fresh one-time QR token
    for an approved MealRequest.
    """
    revoke_active_tokens(meal_request)
    raw_token = generate_opaque_token()
    token_hash = hash_token(raw_token)
    encrypted = encrypt_token(raw_token)
    expires_at = compute_token_expiry(meal_request.meal_date, meal_request.meal_type)

    token = MealToken.objects.create(
        meal_request=meal_request,
        active_request_id=meal_request.id,
        token_hash=token_hash,
        encrypted_token=encrypted,
        status=MealToken.Status.ACTIVE,
        expires_at=expires_at,
        issued_by=issued_by,
    )
    log_audit_event(
        actor=issued_by,
        action="ISSUE_QR_TOKEN",
        target_table="meal_tokens",
        target_id=token.pk,
        new_values={
            "meal_request_id": meal_request.id,
            "expires_at": expires_at.isoformat(),
        },
        request=request,
    )
    return token


def get_student_active_qr_payload(token: MealToken) -> dict | None:
    """
    Safely decrypt an ACTIVE, non-expired token for its owning student
    and return a renderable QR image + metadata (never exposed to other users).
    """
    now = timezone.now()
    if token.status != MealToken.Status.ACTIVE or now > token.expires_at:
        if token.status == MealToken.Status.ACTIVE and now > token.expires_at:
            token.status = MealToken.Status.EXPIRED
            token.active_request_id = None
            token.encrypted_token = None
            token.save(update_fields=["status", "active_request_id", "encrypted_token"])
        return None

    if not token.encrypted_token:
        return None

    raw_token = decrypt_token(token.encrypted_token)
    return {
        "token_id": token.id,
        "meal_request_id": token.meal_request_id,
        "meal_date": str(token.meal_request.meal_date),
        "meal_type": token.meal_request.meal_type.name,
        "meal_type_code": token.meal_request.meal_type.code,
        "status": token.status,
        "issued_at": token.issued_at,
        "expires_at": token.expires_at,
        "qr_image": generate_qr_data_uri(raw_token),
        "token_preview": f"{raw_token[:6]}...{raw_token[-4:]}",
    }


def verify_qr_token(raw_token: str, scanned_by, request=None) -> tuple[bool, int, dict]:
    """
    Atomically validate a scanned QR token and confirm the meal.
    Uses SELECT ... FOR UPDATE row locking to eliminate simultaneous double-scan races.
    Returns (success: bool, http_status: int, payload: dict).
    """
    cleaned = (raw_token or "").strip()
    prefix = cleaned[:12]
    ip = get_client_ip(request)
    now = timezone.now()

    if not cleaned:
        MealVerificationLog.objects.create(
            submitted_token_prefix=prefix,
            outcome=MealVerificationLog.Outcome.INVALID_TOKEN,
            failure_reason="Empty QR token submitted.",
            scanned_by=scanned_by,
            ip_address=ip,
        )
        return False, 400, {
            "verified": False,
            "code": "INVALID_TOKEN",
            "message": "Invalid QR code: empty token.",
        }

    token_hash = hash_token(cleaned)

    with transaction.atomic():
        token = (
            MealToken.objects.select_for_update()
            .select_related(
                "meal_request",
                "meal_request__student",
                "meal_request__student__user",
                "meal_request__student__batch",
                "meal_request__meal_type",
            )
            .filter(token_hash=token_hash)
            .first()
        )

        if token is None:
            MealVerificationLog.objects.create(
                submitted_token_prefix=prefix,
                outcome=MealVerificationLog.Outcome.INVALID_TOKEN,
                failure_reason="Token hash not found.",
                scanned_by=scanned_by,
                ip_address=ip,
            )
            return False, 400, {
                "verified": False,
                "code": "INVALID_TOKEN",
                "message": "Invalid QR code. No matching meal token found.",
            }

        meal_req = token.meal_request
        student = meal_req.student

        if token.status == MealToken.Status.USED:
            MealVerificationLog.objects.create(
                meal_token=token,
                submitted_token_prefix=prefix,
                outcome=MealVerificationLog.Outcome.ALREADY_USED,
                failure_reason="Token was already redeemed.",
                scanned_by=scanned_by,
                ip_address=ip,
            )
            return False, 409, {
                "verified": False,
                "code": "ALREADY_USED",
                "message": "This QR code has already been used.",
                "used_at": token.used_at,
                "student_id": student.student_id,
                "student_name": student.user.full_name,
            }

        if token.status == MealToken.Status.REVOKED:
            MealVerificationLog.objects.create(
                meal_token=token,
                submitted_token_prefix=prefix,
                outcome=MealVerificationLog.Outcome.REVOKED,
                failure_reason="Token was revoked by administration.",
                scanned_by=scanned_by,
                ip_address=ip,
            )
            return False, 400, {
                "verified": False,
                "code": "REVOKED",
                "message": "This QR code has been revoked.",
            }

        if token.status == MealToken.Status.EXPIRED or now > token.expires_at:
            if token.status != MealToken.Status.EXPIRED:
                token.status = MealToken.Status.EXPIRED
                token.active_request_id = None
                token.encrypted_token = None
                token.save(
                    update_fields=["status", "active_request_id", "encrypted_token"]
                )
            MealVerificationLog.objects.create(
                meal_token=token,
                submitted_token_prefix=prefix,
                outcome=MealVerificationLog.Outcome.EXPIRED,
                failure_reason="Token expired past service window.",
                scanned_by=scanned_by,
                ip_address=ip,
            )
            return False, 400, {
                "verified": False,
                "code": "EXPIRED",
                "message": "This QR code has expired.",
                "expires_at": token.expires_at,
            }

        # Reject scans before the meal's service window opens (e.g. tomorrow's lunch QR scanned today)
        valid_from = compute_token_valid_from(meal_req.meal_date, meal_req.meal_type)
        if now < valid_from:
            MealVerificationLog.objects.create(
                meal_token=token,
                submitted_token_prefix=prefix,
                outcome=MealVerificationLog.Outcome.NOT_YET_VALID,
                failure_reason=f"Service window opens at {timezone.localtime(valid_from):%Y-%m-%d %H:%M}.",
                scanned_by=scanned_by,
                ip_address=ip,
            )
            return False, 400, {
                "verified": False,
                "code": "NOT_YET_VALID",
                "message": (
                    f"Too early: this {meal_req.meal_type.name} QR is valid from "
                    f"{timezone.localtime(valid_from):%d %b %Y, %I:%M %p}."
                ),
                "student_id": student.student_id,
                "student_name": student.user.full_name,
            }

        if meal_req.status != MealRequest.Status.APPROVED:
            MealVerificationLog.objects.create(
                meal_token=token,
                submitted_token_prefix=prefix,
                outcome=MealVerificationLog.Outcome.INVALID_REQUEST_STATE,
                failure_reason=f"Meal request is {meal_req.status}, not APPROVED.",
                scanned_by=scanned_by,
                ip_address=ip,
            )
            return False, 400, {
                "verified": False,
                "code": "INVALID_REQUEST_STATE",
                "message": f"Meal request is currently {meal_req.status}.",
            }

        if not student.dining_active:
            MealVerificationLog.objects.create(
                meal_token=token,
                submitted_token_prefix=prefix,
                outcome=MealVerificationLog.Outcome.INACTIVE_STUDENT,
                failure_reason="Student dining access is deactivated.",
                scanned_by=scanned_by,
                ip_address=ip,
            )
            return False, 403, {
                "verified": False,
                "code": "INACTIVE_STUDENT",
                "message": "Student dining access is currently deactivated.",
                "student_id": student.student_id,
                "student_name": student.user.full_name,
            }

        if MealRecord.objects.filter(
            student=student,
            meal_date=meal_req.meal_date,
            meal_type=meal_req.meal_type,
        ).exists():
            MealVerificationLog.objects.create(
                meal_token=token,
                submitted_token_prefix=prefix,
                outcome=MealVerificationLog.Outcome.DUPLICATE_MEAL,
                failure_reason="Confirmed meal already exists for this date and meal type.",
                scanned_by=scanned_by,
                ip_address=ip,
            )
            return False, 409, {
                "verified": False,
                "code": "DUPLICATE_MEAL",
                "message": "Duplicate meal prevented: student already has a confirmed meal for this slot.",
                "student_id": student.student_id,
                "student_name": student.user.full_name,
            }

        # Atomically mark token USED and create the confirmed MealRecord
        try:
            meal_record = MealRecord.objects.create(
                student=student,
                meal_date=meal_req.meal_date,
                meal_type=meal_req.meal_type,
                meal_request=meal_req,
                verification_method=MealRecord.VerificationMethod.QR_SCAN,
                verified_by=scanned_by,
                verified_at=now,
            )
        except IntegrityError:
            MealVerificationLog.objects.create(
                meal_token=token,
                submitted_token_prefix=prefix,
                outcome=MealVerificationLog.Outcome.DUPLICATE_MEAL,
                failure_reason="Database unique constraint prevented duplicate meal.",
                scanned_by=scanned_by,
                ip_address=ip,
            )
            return False, 409, {
                "verified": False,
                "code": "DUPLICATE_MEAL",
                "message": "Duplicate meal prevented.",
            }

        token.status = MealToken.Status.USED
        token.used_at = now
        token.active_request_id = None
        token.encrypted_token = None
        token.save(
            update_fields=["status", "used_at", "active_request_id", "encrypted_token"]
        )

        MealVerificationLog.objects.create(
            meal_token=token,
            meal_record=meal_record,
            submitted_token_prefix=prefix,
            outcome=MealVerificationLog.Outcome.SUCCESS,
            scanned_by=scanned_by,
            ip_address=ip,
            attempted_at=now,
        )

        return True, 200, {
            "verified": True,
            "code": "SUCCESS",
            "message": "Meal verified and confirmed successfully!",
            "meal_record_id": meal_record.id,
            "student_name": student.user.full_name,
            "student_id": student.student_id,
            "batch": student.batch.name,
            "meal_type": meal_req.meal_type.name,
            "meal_type_code": meal_req.meal_type.code,
            "meal_date": str(meal_req.meal_date),
            "verified_at": now,
        }
