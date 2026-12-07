"""
Core configuration & campus-wide announcements models.
"""
from django.conf import settings
from django.db import models


class DiningSettings(models.Model):
    """Singleton table storing configurable NITER DINING rules."""

    lunch_request_deadline_hours = models.PositiveSmallIntegerField(
        default=4,
        help_text="Hours before lunch service start when requests close.",
    )
    dinner_request_deadline_hours = models.PositiveSmallIntegerField(
        default=4,
        help_text="Hours before dinner service start when requests close.",
    )
    cancellation_deadline_hours = models.PositiveSmallIntegerField(
        default=2,
        help_text="Hours before service start when students can still cancel.",
    )
    max_advance_request_days = models.PositiveSmallIntegerField(
        default=7,
        help_text="Maximum number of days in advance a student can request a meal.",
    )
    qr_grace_minutes_before = models.PositiveSmallIntegerField(
        default=30,
        help_text="Minutes before meal service start when QR token becomes usable.",
    )
    qr_grace_minutes_after = models.PositiveSmallIntegerField(
        default=30,
        help_text="Minutes after meal service end before QR token expires.",
    )
    auto_approve_requests = models.BooleanField(
        default=False,
        help_text="If true, new student requests are automatically approved.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "dining_settings"
        verbose_name = "Dining Settings"
        verbose_name_plural = "Dining Settings"

    @classmethod
    def get_solo(cls) -> "DiningSettings":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self) -> str:
        return "NITER DINING Global Settings"


class Announcement(models.Model):
    class Priority(models.TextChoices):
        NORMAL = "NORMAL", "Normal"
        IMPORTANT = "IMPORTANT", "Important"
        URGENT = "URGENT", "Urgent"

    title = models.CharField(max_length=200)
    body = models.TextField()
    priority = models.CharField(
        max_length=15, choices=Priority.choices, default=Priority.NORMAL
    )
    is_active = models.BooleanField(default=True, db_index=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="posted_announcements",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "announcements"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_active", "expires_at"], name="idx_ann_active_exp"),
        ]

    def __str__(self) -> str:
        return self.title
