from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.accounts.models import Student


class MealType(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=40)
    service_start = models.TimeField()
    service_end = models.TimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["service_start"]

    def __str__(self):
        return self.name

    def clean(self):
        if self.service_end <= self.service_start:
            raise ValidationError("Service end must be after service start.")


class DiningSetting(models.Model):
    """Singleton row with configurable dining rules."""

    advance_days = models.PositiveSmallIntegerField(default=7)
    request_cutoff_hour = models.PositiveSmallIntegerField(default=21)
    token_grace_minutes = models.PositiveSmallIntegerField(default=30)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Dining settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Dining settings"


class Menu(models.Model):
    date = models.DateField(db_index=True)
    meal_type = models.ForeignKey(MealType, on_delete=models.PROTECT, related_name="menus")
    description = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="created_menus")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "meal_type__service_start"]
        constraints = [
            models.UniqueConstraint(fields=["date", "meal_type"], name="uniq_menu_date_meal_type"),
        ]

    def __str__(self):
        return f"{self.date} {self.meal_type.code}"


class MenuItem(models.Model):
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=200, blank=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.name


class Announcement(models.Model):
    title = models.CharField(max_length=150)
    body = models.TextField()
    is_active = models.BooleanField(default=True, db_index=True)
    published_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title


class MealRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="meal_requests")
    meal_date = models.DateField(db_index=True)
    meal_type = models.ForeignKey(MealType, on_delete=models.PROTECT, related_name="meal_requests")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviewed_requests"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-meal_date", "meal_type__service_start"]
        constraints = [
            models.UniqueConstraint(fields=["student", "meal_date", "meal_type"], name="uniq_student_date_meal_type_request"),
        ]
        indexes = [models.Index(fields=["meal_date", "meal_type", "status"])]

    def __str__(self):
        return f"{self.student.student_id} {self.meal_date} {self.meal_type.code} [{self.status}]"

    @property
    def is_cancellable(self):
        now = timezone.localtime()
        if self.status not in (self.Status.PENDING, self.Status.APPROVED):
            return False
        if hasattr(self, "meal_record"):
            return False
        return self.meal_date >= now.date()


class MealToken(models.Model):
    """One active token per request. Only the SHA-256 hash of the opaque token is stored."""

    request = models.OneToOneField(MealRequest, on_delete=models.CASCADE, related_name="token")
    token_hash = models.CharField(max_length=64, unique=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        indexes = [models.Index(fields=["expires_at"])]

    @property
    def is_usable(self):
        return self.used_at is None and self.revoked_at is None and self.expires_at > timezone.now()

    def __str__(self):
        return f"token for request {self.request_id}"


class MealRecord(models.Model):
    class Method(models.TextChoices):
        QR = "qr", "QR Scan"
        MANUAL = "manual", "Admin Entry"

    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="meal_records")
    meal_date = models.DateField(db_index=True)
    meal_type = models.ForeignKey(MealType, on_delete=models.PROTECT, related_name="meal_records")
    request = models.OneToOneField(MealRequest, null=True, blank=True, on_delete=models.SET_NULL, related_name="meal_record")
    token = models.OneToOneField(MealToken, null=True, blank=True, on_delete=models.SET_NULL, related_name="meal_record")
    method = models.CharField(max_length=10, choices=Method.choices)
    verified_at = models.DateTimeField(default=timezone.now)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-meal_date", "meal_type__service_start"]
        constraints = [
            models.UniqueConstraint(fields=["student", "meal_date", "meal_type"], name="uniq_confirmed_meal"),
        ]
        indexes = [models.Index(fields=["meal_date", "meal_type", "method"])]

    def __str__(self):
        return f"{self.student.student_id} {self.meal_date} {self.meal_type.code}"


class MealVerificationLog(models.Model):
    class Result(models.TextChoices):
        SUCCESS = "success", "Success"
        INVALID = "invalid", "Invalid token"
        USED = "used", "Already used"
        REVOKED = "revoked", "Revoked"
        EXPIRED = "expired", "Expired"
        OUTSIDE_WINDOW = "outside_window", "Outside service window"
        NOT_APPROVED = "not_approved", "Request not approved"
        DUPLICATE = "duplicate", "Duplicate meal"
        NOT_FOUND = "not_found", "No matching request"

    student = models.ForeignKey(Student, null=True, blank=True, on_delete=models.SET_NULL, related_name="verification_logs")
    token = models.ForeignKey(MealToken, null=True, blank=True, on_delete=models.SET_NULL, related_name="verification_logs")
    result = models.CharField(max_length=20, choices=Result.choices, db_index=True)
    message = models.CharField(max_length=255)
    scanned_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.result} at {self.created_at:%Y-%m-%d %H:%M}"
