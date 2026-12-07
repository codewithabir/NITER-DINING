"""
MealRequest and MealRecord models.
- A MealRequest is NOT a confirmed meal.
- Only rows in MealRecord (via QR_SCAN or authorized MANUAL_ENTRY) count as confirmed meals.
- Database unique constraints strictly prevent duplicate requests and duplicate confirmed meals.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.menus.models import MealType
from apps.students.models import Student


class MealRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="meal_requests",
    )
    meal_date = models.DateField(db_index=True)
    meal_type = models.ForeignKey(
        MealType,
        on_delete=models.PROTECT,
        related_name="meal_requests",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    requested_at = models.DateTimeField(default=timezone.now)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reviewed_meal_requests",
        null=True,
        blank=True,
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "meal_requests"
        ordering = ["-meal_date", "-requested_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "meal_date", "meal_type"],
                name="uq_meal_request_student_date_type",
            ),
        ]
        indexes = [
            models.Index(
                fields=["meal_date", "meal_type", "status"],
                name="idx_req_date_type_status",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"{self.student.student_id} | {self.meal_date} "
            f"{self.meal_type.code} ({self.status})"
        )


class MealRecord(models.Model):
    class VerificationMethod(models.TextChoices):
        QR_SCAN = "QR_SCAN", "QR Scan"
        MANUAL_ENTRY = "MANUAL_ENTRY", "Admin Manual Entry"

    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="meal_records",
    )
    meal_date = models.DateField(db_index=True)
    meal_type = models.ForeignKey(
        MealType,
        on_delete=models.PROTECT,
        related_name="meal_records",
    )
    meal_request = models.OneToOneField(
        MealRequest,
        on_delete=models.PROTECT,
        related_name="confirmed_record",
        null=True,
        blank=True,
    )
    verification_method = models.CharField(
        max_length=20,
        choices=VerificationMethod.choices,
        db_index=True,
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="verified_meal_records",
    )
    verified_at = models.DateTimeField(default=timezone.now, db_index=True)
    manual_reason = models.TextField(blank=True, default="")

    class Meta:
        db_table = "meal_records"
        ordering = ["-meal_date", "-verified_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "meal_date", "meal_type"],
                name="uq_confirmed_meal_student_date_type",
            ),
        ]
        indexes = [
            models.Index(
                fields=["meal_date", "meal_type"],
                name="idx_record_date_type",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"CONFIRMED: {self.student.student_id} | {self.meal_date} "
            f"{self.meal_type.code} [{self.verification_method}]"
        )
