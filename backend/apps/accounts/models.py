from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Single user table for every role, with a role discriminator.

    Students additionally have a Student profile carrying their Student ID,
    batch and dining enrolment flag.
    """

    class Role(models.TextChoices):
        SUPER_ADMIN = "super_admin", "Super Admin"
        MANAGER = "manager", "Dining Manager"
        ACCOUNTANT = "accountant", "Accountant"
        MEAL_MANAGER = "meal_manager", "Meal Manager"
        STUDENT = "student", "Student"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT, db_index=True)
    phone = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ["first_name", "last_name", "username"]

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.SUPER_ADMIN
        super().save(*args, **kwargs)

    @property
    def full_name(self):
        return self.get_full_name().strip() or self.username

    @property
    def is_staff_role(self):
        return self.role != self.Role.STUDENT

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class Batch(models.Model):
    name = models.CharField(max_length=50, unique=True)
    year = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-year", "name"]
        verbose_name_plural = "batches"

    def __str__(self):
        return self.name


class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.PROTECT, related_name="student_profile")
    student_id = models.CharField(max_length=30, unique=True)
    batch = models.ForeignKey(Batch, on_delete=models.PROTECT, related_name="students")
    department = models.CharField(max_length=100, default="Textile Engineering")
    session = models.CharField(max_length=50, blank=True)
    dining_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["student_id"]
        indexes = [models.Index(fields=["batch", "dining_active"])]

    def __str__(self):
        return f"{self.student_id} - {self.user.full_name}"
