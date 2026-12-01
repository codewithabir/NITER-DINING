"""Dining business rules.

Everything here is backend-enforced: request windows, token issuing/expiry,
one-time atomic QR verification and duplicate prevention.
"""
import base64
import hashlib
import io
import secrets
from datetime import datetime, time, timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import Student

from .models import (
    DiningSetting,
    MealRecord,
    MealRequest,
    MealToken,
    MealType,
    MealVerificationLog,
    Menu,
)


class DiningError(Exception):
    """Raised for a business-rule violation; views turn this into a 400."""

    def __init__(self, message, code="invalid", status_code=400):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_raw_token() -> str:
    # 256 bits of cryptographic entropy, URL-safe, contains no personal data.
    return secrets.token_urlsafe(32)


def qr_png_data_url(raw_token: str) -> str:
    import qrcode

    img = qrcode.make(raw_token, box_size=8, border=2)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def token_expiry_for(meal_date, meal_type: MealType):
    grace = DiningSetting.get_solo().token_grace_minutes
    naive = datetime.combine(meal_date, meal_type.service_end)
    local = timezone.make_aware(naive, timezone.get_current_timezone())
    return local + timedelta(minutes=grace)


def service_window(meal_date, meal_type: MealType):
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(meal_date, meal_type.service_start), tz) - timedelta(hours=1)
    end = token_expiry_for(meal_date, meal_type)
    return start, end


def issue_token(request_obj: MealRequest, user=None):
    """Revoke any active token and issue a new opaque one-time token.

    Returns (token, raw_token). The plaintext is never persisted; the caller
    must show it once (QR display) and it can always be reissued safely.
    """
    now = timezone.now()
    with transaction.atomic():
        # A request carries at most one token row (OneToOne). Reissuing replaces
        # any previous (used or revoked) token row so a fresh opaque value can be
        # generated; callers ensure the meal has not yet been verified.
        MealToken.objects.filter(request=request_obj).delete()
        raw = generate_raw_token()
        token = MealToken.objects.create(
            request=request_obj,
            token_hash=hash_token(raw),
            expires_at=token_expiry_for(request_obj.meal_date, request_obj.meal_type),
            issued_by=user,
        )
    return token, raw


def validate_request_window(meal_date, meal_type: MealType, now=None):
    now = now or timezone.localtime()
    today = now.date()
    settings_obj = DiningSetting.get_solo()

    if meal_date < today:
        raise DiningError("You cannot request a meal for a past date.")
    if (meal_date - today).days > settings_obj.advance_days:
        raise DiningError(f"Meal requests open at most {settings_obj.advance_days} days ahead.")
    start, end = service_window(meal_date, meal_type)
    if meal_date == today and now >= end:
        raise DiningError(f"{meal_type.name} service has closed for today.")
    if meal_date > today:
        deadline_date = meal_date - timedelta(days=1)
        deadline = timezone.make_aware(
            datetime.combine(deadline_date, time(hour=settings_obj.request_cutoff_hour)), timezone.get_current_timezone()
        )
        if now >= deadline:
            raise DiningError(
                f"Requests for {meal_date} closed at {settings_obj.request_cutoff_hour}:00 the previous day."
            )
    if not Menu.objects.filter(date=meal_date, meal_type=meal_type, is_published=True).exists():
        raise DiningError("The menu for this meal has not been published yet.")


def create_meal_request(student: Student, meal_date, meal_type: MealType):
    if not student.dining_active:
        raise DiningError("Your dining access is inactive. Contact the dining manager.")
    validate_request_window(meal_date, meal_type)
    if MealRequest.objects.filter(student=student, meal_date=meal_date, meal_type=meal_type).exists():
        raise DiningError("You already have a request for this date and meal.", code="duplicate")
    try:
        with transaction.atomic():
            return MealRequest.objects.create(student=student, meal_date=meal_date, meal_type=meal_type)
    except IntegrityError:
        raise DiningError("You already have a request for this date and meal.", code="duplicate")


def cancel_request(request_obj: MealRequest):
    if not request_obj.is_cancellable:
        raise DiningError("This request can no longer be cancelled.")
    request_obj.status = MealRequest.Status.CANCELLED
    request_obj.save(update_fields=["status"])
    MealToken.objects.filter(request=request_obj, used_at__isnull=True, revoked_at__isnull=True).update(
        revoked_at=timezone.now()
    )
    return request_obj


def approve_request(request_obj: MealRequest, user, note=""):
    with transaction.atomic():
        locked = MealRequest.objects.select_for_update().get(pk=request_obj.pk)
        if locked.status != MealRequest.Status.PENDING:
            raise DiningError("Only pending requests can be approved.")
        locked.status = MealRequest.Status.APPROVED
        locked.reviewed_by = user
        locked.reviewed_at = timezone.now()
        locked.review_note = note
        locked.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_note"])
        issue_token(locked, user)
    return locked


def reject_request(request_obj: MealRequest, user, note=""):
    with transaction.atomic():
        locked = MealRequest.objects.select_for_update().get(pk=request_obj.pk)
        if locked.status != MealRequest.Status.PENDING:
            raise DiningError("Only pending requests can be rejected.")
        locked.status = MealRequest.Status.REJECTED
        locked.reviewed_by = user
        locked.reviewed_at = timezone.now()
        locked.review_note = note
        locked.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_note"])
        MealToken.objects.filter(request=locked, used_at__isnull=True, revoked_at__isnull=True).update(
            revoked_at=timezone.now()
        )
    return locked


def log_verification(result, message, request_obj=None, token=None, user=None, ip=None):
    MealVerificationLog.objects.create(
        student=request_obj.student if request_obj else None,
        token=token,
        result=result,
        message=message,
        scanned_by=user,
        ip_address=ip,
    )


def _reject(code, message, result, request_obj=None, token=None, status_code=400):
    error = DiningError(message, code=code, status_code=status_code)
    error.log_result = result
    error.request_obj = request_obj
    error.token = token
    return error


def verify_qr(raw_token, user, ip=None):
    """Atomically verify a QR token and confirm the meal at most once.

    Returns (student, record, token). Raises DiningError with a machine-readable
    code on every rejection. A verification log is written after the transaction
    finishes so failed attempts are never rolled back with it.
    """
    raw_token = (raw_token or "").strip()
    if not raw_token:
        log_verification(MealVerificationLog.Result.INVALID, "Empty QR payload", user=user, ip=ip)
        raise DiningError("The QR code is empty or invalid.", code="invalid")

    token_hash = hash_token(raw_token)
    now = timezone.now()

    try:
        with transaction.atomic():
            token = (
                MealToken.objects.select_for_update()
                .select_related("request__student__user", "request__student__batch", "request__meal_type")
                .filter(token_hash=token_hash)
                .first()
            )
            if token is None:
                raise _reject("invalid", "Invalid QR code.", MealVerificationLog.Result.INVALID)

            req = token.request
            student = req.student
            if token.used_at is not None:
                raise _reject(
                    "used", "This QR code has already been used.", MealVerificationLog.Result.USED, req, token, 409
                )
            if token.revoked_at is not None:
                raise _reject(
                    "revoked",
                    "This QR code was revoked. Ask the student to reissue it.",
                    MealVerificationLog.Result.REVOKED,
                    req,
                    token,
                    409,
                )
            if req.status != MealRequest.Status.APPROVED:
                raise _reject(
                    "not_approved",
                    "The meal request is not approved.",
                    MealVerificationLog.Result.NOT_APPROVED,
                    req,
                    token,
                )
            if now > token.expires_at:
                raise _reject(
                    "expired", "This QR code has expired.", MealVerificationLog.Result.EXPIRED, req, token, 409
                )

            window_start, _ = service_window(req.meal_date, req.meal_type)
            if now < window_start:
                raise _reject(
                    "outside_window",
                    f"{req.meal_type.name} service opens at {req.meal_type.service_start:%H:%M}.",
                    MealVerificationLog.Result.OUTSIDE_WINDOW,
                    req,
                    token,
                )
            if now.date() != req.meal_date:
                raise _reject(
                    "outside_window",
                    "This QR code is for a different meal date.",
                    MealVerificationLog.Result.OUTSIDE_WINDOW,
                    req,
                    token,
                )

            if MealRecord.objects.filter(student=student, meal_date=req.meal_date, meal_type=req.meal_type).exists():
                raise _reject(
                    "duplicate",
                    "This meal has already been confirmed.",
                    MealVerificationLog.Result.DUPLICATE,
                    req,
                    token,
                    409,
                )

            try:
                record = MealRecord.objects.create(
                    student=student,
                    meal_date=req.meal_date,
                    meal_type=req.meal_type,
                    request=req,
                    token=token,
                    method=MealRecord.Method.QR,
                    verified_by=user,
                )
            except IntegrityError:
                raise _reject(
                    "duplicate",
                    "This meal has already been confirmed.",
                    MealVerificationLog.Result.DUPLICATE,
                    req,
                    token,
                    409,
                )

            token.used_at = now
            token.save(update_fields=["used_at"])
        log_verification(MealVerificationLog.Result.SUCCESS, "Meal confirmed", req, token, user, ip)
        return student, record, token
    except DiningError as exc:
        if getattr(exc, "log_result", None):
            log_verification(exc.log_result, exc.message, exc.request_obj, exc.token, user, ip)
        raise


def manual_meal_entry(student: Student, meal_date, meal_type: MealType, user, reason: str, ip=None):
    if not reason or len(reason.strip()) < 5:
        raise DiningError("A reason of at least 5 characters is required for a manual entry.")
    with transaction.atomic():
        existing = MealRecord.objects.filter(student=student, meal_date=meal_date, meal_type=meal_type).first()
        if existing:
            raise DiningError("This meal is already confirmed for the student.", code="duplicate", status_code=409)
        request_obj = (
            MealRequest.objects.select_for_update()
            .filter(student=student, meal_date=meal_date, meal_type=meal_type)
            .first()
        )
        if request_obj is None:
            raise DiningError("No meal request exists for this student, date and meal type.", code="not_found")
        if request_obj.status in (MealRequest.Status.REJECTED, MealRequest.Status.CANCELLED):
            raise DiningError("The meal request was rejected or cancelled.", code="not_approved")
        token, _ = issue_token(request_obj, user)
        MealToken.objects.filter(pk=token.pk).update(used_at=timezone.now())
        try:
            record = MealRecord.objects.create(
                student=student,
                meal_date=meal_date,
                meal_type=meal_type,
                request=request_obj,
                token=token,
                method=MealRecord.Method.MANUAL,
                verified_by=user,
                note=reason.strip(),
            )
        except IntegrityError:
            raise DiningError("This meal is already confirmed for the student.", code="duplicate", status_code=409)
    log_verification(
        MealVerificationLog.Result.SUCCESS,
        f"Manual entry by {user.full_name}: {reason.strip()}",
        request_obj,
        token,
        user,
        ip,
    )
    return record


def student_overview(student: Student):
    """Small aggregate used by admin student detail view."""
    from apps.finance.services import student_finance_summary

    return {
        "meals_total": student.meal_records.count(),
        "finance": student_finance_summary(student),
    }
