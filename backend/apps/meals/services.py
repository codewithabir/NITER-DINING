"""
Business logic services for Meal Requests, Approvals, Cancellations, and Manual Meal Entries.
"""
from datetime import datetime, timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.audit.services import log_audit_event
from apps.core.models import DiningSettings
from apps.menus.models import MealType
from apps.qr_verification.models import MealToken
from apps.qr_verification.services import issue_token_for_request, revoke_active_tokens
from apps.students.models import Student

from .models import MealRecord, MealRequest


def _service_start_dt(meal_date, meal_type: MealType) -> datetime:
    naive = datetime.combine(meal_date, meal_type.service_start_time)
    return timezone.make_aware(naive, timezone.get_current_timezone())


@transaction.atomic
def create_student_meal_request(
    *,
    student: Student,
    meal_date,
    meal_type: MealType,
    request=None,
) -> MealRequest:
    if not student.dining_active:
        raise ValidationError("Your dining access is currently inactive.")

    settings_obj = DiningSettings.get_solo()
    today = timezone.localdate()
    now = timezone.now()

    if meal_date < today:
        raise ValidationError("Cannot request meals for past dates.")

    if meal_date > today + timedelta(days=settings_obj.max_advance_request_days):
        raise ValidationError(
            f"You can only request meals up to {settings_obj.max_advance_request_days} days in advance."
        )

    # Check request deadline based on configurable hours before service start
    deadline_hours = (
        settings_obj.lunch_request_deadline_hours
        if meal_type.code == MealType.Code.LUNCH
        else settings_obj.dinner_request_deadline_hours
    )
    deadline_dt = _service_start_dt(meal_date, meal_type) - timedelta(hours=deadline_hours)
    if now > deadline_dt:
        raise ValidationError(
            f"Request deadline passed for {meal_type.name} on {meal_date} "
            f"(closed at {timezone.localtime(deadline_dt):%I:%M %p})."
        )

    existing = MealRequest.objects.filter(
        student=student, meal_date=meal_date, meal_type=meal_type
    ).first()

    if existing:
        if existing.status == MealRequest.Status.CANCELLED:
            # Reactivate previously cancelled request cleanly
            existing.status = MealRequest.Status.PENDING
            existing.requested_at = now
            existing.reviewed_by = None
            existing.reviewed_at = None
            existing.rejection_reason = ""
            existing.save()
            meal_req = existing
        else:
            raise ValidationError(
                f"You already have a {existing.get_status_display()} request for "
                f"{meal_type.name} on {meal_date}."
            )
    else:
        meal_req = MealRequest.objects.create(
            student=student,
            meal_date=meal_date,
            meal_type=meal_type,
            status=MealRequest.Status.PENDING,
            requested_at=now,
        )

    if settings_obj.auto_approve_requests:
        approve_meal_request(meal_req, reviewer=student.user, request=request)

    return meal_req


@transaction.atomic
def cancel_meal_request(
    meal_req: MealRequest,
    actor,
    *,
    is_manager_override: bool = False,
    request=None,
) -> MealRequest:
    if MealRecord.objects.filter(meal_request=meal_req).exists():
        raise ValidationError("Cannot cancel a meal that has already been verified/confirmed.")

    if meal_req.status in (MealRequest.Status.CANCELLED, MealRequest.Status.REJECTED):
        raise ValidationError(f"Request is already {meal_req.status}.")

    if not is_manager_override:
        settings_obj = DiningSettings.get_solo()
        cutoff = _service_start_dt(meal_req.meal_date, meal_req.meal_type) - timedelta(
            hours=settings_obj.cancellation_deadline_hours
        )
        if timezone.now() > cutoff:
            raise ValidationError(
                f"Cancellation window closed ({settings_obj.cancellation_deadline_hours}h before service)."
            )

    prev_status = meal_req.status
    meal_req.status = MealRequest.Status.CANCELLED
    meal_req.save(update_fields=["status", "updated_at"])
    revoke_active_tokens(meal_req)

    log_audit_event(
        actor=actor,
        action="CANCEL_MEAL_REQUEST",
        target_table="meal_requests",
        target_id=meal_req.pk,
        previous_values={"status": prev_status},
        new_values={"status": meal_req.status, "manager_override": is_manager_override},
        request=request,
    )
    return meal_req


@transaction.atomic
def approve_meal_request(meal_req: MealRequest, reviewer, request=None) -> tuple[MealRequest, MealToken]:
    if not meal_req.student.dining_active:
        raise ValidationError("Cannot approve request: student dining access is inactive.")
    if meal_req.status == MealRequest.Status.CANCELLED:
        raise ValidationError("Cannot approve a cancelled request.")

    prev_status = meal_req.status
    meal_req.status = MealRequest.Status.APPROVED
    meal_req.reviewed_by = reviewer
    meal_req.reviewed_at = timezone.now()
    meal_req.rejection_reason = ""
    meal_req.save(
        update_fields=["status", "reviewed_by", "reviewed_at", "rejection_reason", "updated_at"]
    )

    token = issue_token_for_request(meal_req, issued_by=reviewer, request=request)
    log_audit_event(
        actor=reviewer,
        action="APPROVE_MEAL_REQUEST",
        target_table="meal_requests",
        target_id=meal_req.pk,
        previous_values={"status": prev_status},
        new_values={"status": meal_req.status, "token_id": token.pk},
        request=request,
    )
    return meal_req, token


@transaction.atomic
def reject_meal_request(
    meal_req: MealRequest, reviewer, reason: str = "", request=None
) -> MealRequest:
    if MealRecord.objects.filter(meal_request=meal_req).exists():
        raise ValidationError("Cannot reject a meal that has already been confirmed.")

    prev_status = meal_req.status
    meal_req.status = MealRequest.Status.REJECTED
    meal_req.reviewed_by = reviewer
    meal_req.reviewed_at = timezone.now()
    meal_req.rejection_reason = reason or ""
    meal_req.save(
        update_fields=["status", "reviewed_by", "reviewed_at", "rejection_reason", "updated_at"]
    )
    revoke_active_tokens(meal_req)

    log_audit_event(
        actor=reviewer,
        action="REJECT_MEAL_REQUEST",
        target_table="meal_requests",
        target_id=meal_req.pk,
        previous_values={"status": prev_status},
        new_values={"status": meal_req.status, "reason": meal_req.rejection_reason},
        request=request,
    )
    return meal_req


@transaction.atomic
def create_manual_meal_entry(
    *,
    student: Student,
    meal_date,
    meal_type: MealType,
    reason: str,
    manager,
    request=None,
) -> MealRecord:
    if not student.dining_active:
        raise ValidationError("Student dining access is deactivated.")
    if not reason or not reason.strip():
        raise ValidationError("A reason is required for manual meal entry.")

    if MealRecord.objects.filter(
        student=student, meal_date=meal_date, meal_type=meal_type
    ).exists():
        raise ValidationError(
            f"Student {student.student_id} already has a confirmed {meal_type.name} on {meal_date}."
        )

    # Link to an existing approved/pending request if one exists and revoke any active QR token
    existing_req = MealRequest.objects.filter(
        student=student, meal_date=meal_date, meal_type=meal_type
    ).first()
    if existing_req:
        if existing_req.status != MealRequest.Status.APPROVED:
            existing_req.status = MealRequest.Status.APPROVED
            existing_req.reviewed_by = manager
            existing_req.reviewed_at = timezone.now()
            existing_req.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
        revoke_active_tokens(existing_req)

    try:
        record = MealRecord.objects.create(
            student=student,
            meal_date=meal_date,
            meal_type=meal_type,
            meal_request=existing_req,
            verification_method=MealRecord.VerificationMethod.MANUAL_ENTRY,
            verified_by=manager,
            verified_at=timezone.now(),
            manual_reason=reason.strip(),
        )
    except IntegrityError as exc:
        raise ValidationError("Duplicate confirmed meal prevented.") from exc

    log_audit_event(
        actor=manager,
        action="MANUAL_MEAL_ENTRY",
        target_table="meal_records",
        target_id=record.pk,
        new_values={
            "student_id": student.student_id,
            "meal_date": str(meal_date),
            "meal_type": meal_type.code,
            "reason": record.manual_reason,
        },
        request=request,
    )
    return record
