"""
Batch and Student relational models.
- Batch is maintained as a separate entity (1 Batch : N Students).
- Student ID is globally unique; Batch is NOT unique per student.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class Batch(models.Model):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=32, unique=True)
    department = models.CharField(max_length=120, blank=True, default="")
    intake_year = models.PositiveSmallIntegerField()
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "batches"
        ordering = ["-intake_year", "name"]
        verbose_name_plural = "Batches"

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class Student(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="student_profile",
    )
    batch = models.ForeignKey(
        Batch,
        on_delete=models.PROTECT,
        related_name="students",
    )
    student_id = models.CharField(max_length=40, unique=True, db_index=True)
    room_number = models.CharField(max_length=32, blank=True, default="")
    hall_name = models.CharField(max_length=100, blank=True, default="NITER Main Hall")
    guardian_phone = models.CharField(max_length=25, blank=True, default="")
    dining_active = models.BooleanField(default=True, db_index=True)
    joined_date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "students"
        ordering = ["student_id"]
        indexes = [
            models.Index(
                fields=["batch", "dining_active"], name="idx_student_batch_active"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.student_id} — {self.user.full_name}"
