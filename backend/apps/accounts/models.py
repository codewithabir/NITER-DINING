"""
Custom User model with Role-Based Access Control (RBAC) for NITER DINING.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
        DINING_MANAGER = "DINING_MANAGER", "Dining Manager"
        ACCOUNTANT = "ACCOUNTANT", "Accountant"
        MEAL_MANAGER = "MEAL_MANAGER", "Meal Manager"
        STUDENT = "STUDENT", "Student"

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=25, blank=True, default="")
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    REQUIRED_FIELDS = ["email", "full_name"]

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["role", "is_active"], name="idx_users_role_active"),
        ]

    def __str__(self) -> str:
        return f"{self.full_name or self.username} ({self.get_role_display()})"

    @property
    def is_admin_staff(self) -> bool:
        return self.role in {
            self.Role.SUPER_ADMIN,
            self.Role.DINING_MANAGER,
            self.Role.ACCOUNTANT,
            self.Role.MEAL_MANAGER,
        }
