"""
Dynamic QR Meal Token & Verification Log models.
Security highlights:
- `token_hash` stores a SHA-256 hex digest (unique).
- `encrypted_token` stores a Fernet-encrypted copy ONLY while status == ACTIVE,
  enabling safe student QR redisplay after a page reload. Cleared when used/revoked/expired.
- `active_request_id` is set to `meal_request_id` ONLY while status == ACTIVE (NULL otherwise)
  and has a UNIQUE constraint so MySQL guarantees at most one active token per request.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.meals.models import MealRecord, MealRequest


class MealToken(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        USED = "USED", "Used"
        EXPIRED = "EXPIRED", "Expired"
        REVOKED = "REVOKED", "Revoked"

    meal_request = models.ForeignKey(
        MealRequest,
        on_delete=models.PROTECT,
        related_name="tokens",
    )
    active_request_id = models.BigIntegerField(
        unique=True,
        null=True,
        blank=True,
        help_text="Populated with meal_request_id only when status is ACTIVE to enforce single active token.",
    )
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    encrypted_token = models.TextField(null=True, blank=True)
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    issued_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="issued_meal_tokens",
    )

    class Meta:
        db_table = "meal_tokens"
        ordering = ["-issued_at"]
        indexes = [
            models.Index(
                fields=["meal_request", "status"], name="idx_token_req_status"
            ),
        ]

    def __str__(self) -> str:
        return f"Token#{self.pk} for Req#{self.meal_request_id} ({self.status})"


class MealVerificationLog(models.Model):
    class Outcome(models.TextChoices):
        SUCCESS = "SUCCESS", "Success"
        INVALID_TOKEN = "INVALID_TOKEN", "Invalid Token"
        EXPIRED = "EXPIRED", "Expired Token"
        NOT_YET_VALID = "NOT_YET_VALID", "Not Yet Valid"
        ALREADY_USED = "ALREADY_USED", "Already Used"
        REVOKED = "REVOKED", "Revoked Token"
        DUPLICATE_MEAL = "DUPLICATE_MEAL", "Duplicate Meal"
        INACTIVE_STUDENT = "INACTIVE_STUDENT", "Inactive Student"
        INVALID_REQUEST_STATE = "INVALID_REQUEST_STATE", "Invalid Request State"

    meal_token = models.ForeignKey(
        MealToken,
        on_delete=models.PROTECT,
        related_name="verification_logs",
        null=True,
        blank=True,
    )
    meal_record = models.ForeignKey(
        MealRecord,
        on_delete=models.PROTECT,
        related_name="verification_logs",
        null=True,
        blank=True,
    )
    submitted_token_prefix = models.CharField(max_length=12, blank=True, default="")
    outcome = models.CharField(
        max_length=24, choices=Outcome.choices, db_index=True
    )
    failure_reason = models.CharField(max_length=255, blank=True, default="")
    scanned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="qr_scan_logs",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    attempted_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "meal_verification_logs"
        ordering = ["-attempted_at"]
        indexes = [
            models.Index(
                fields=["attempted_at", "outcome"], name="idx_verif_time_outcome"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.outcome} by {self.scanned_by_id} at {self.attempted_at:%Y-%m-%d %H:%M}"
