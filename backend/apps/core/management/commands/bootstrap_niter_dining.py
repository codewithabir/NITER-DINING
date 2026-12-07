"""
Idempotent bootstrap command for NITER DINING.
Seeds required system reference data:
- MealType (LUNCH, DINNER)
- ExpenseCategory (Rice, Fish, Meat, Vegetables, Oil and Spices, Gas, Other Expenses)
- DiningSettings singleton
- Initial Super Admin account
"""
import os
from datetime import time

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import User
from apps.core.models import DiningSettings
from apps.finance.models import ExpenseCategory
from apps.menus.models import MealType


class Command(BaseCommand):
    help = "Bootstrap required reference data and initial Super Admin for NITER DINING."

    def add_arguments(self, parser):
        parser.add_argument(
            "--admin-username",
            default=os.environ.get("INITIAL_ADMIN_USERNAME", "admin"),
        )
        parser.add_argument(
            "--admin-email",
            default=os.environ.get("INITIAL_ADMIN_EMAIL", "admin@niter.edu.bd"),
        )
        parser.add_argument(
            "--admin-password",
            default=os.environ.get("INITIAL_ADMIN_PASSWORD", "Admin@12345"),
        )

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Seed Meal Types
        meal_types = [
            {
                "code": MealType.Code.LUNCH,
                "name": "Lunch",
                "request_cutoff_time": time(9, 0),
                "service_start_time": time(12, 30),
                "service_end_time": time(15, 0),
            },
            {
                "code": MealType.Code.DINNER,
                "name": "Dinner",
                "request_cutoff_time": time(16, 0),
                "service_start_time": time(20, 0),
                "service_end_time": time(22, 30),
            },
        ]
        for mt in meal_types:
            MealType.objects.get_or_create(code=mt["code"], defaults=mt)
        self.stdout.write(self.style.SUCCESS("Meal types ready (LUNCH, DINNER)."))

        # 2. Seed Expense Categories
        categories = [
            ("Rice", "rice", True),
            ("Fish", "fish", True),
            ("Meat", "meat", True),
            ("Vegetables", "vegetables", True),
            ("Oil and Spices", "oil-and-spices", True),
            ("Gas", "gas", False),
            ("Other Expenses", "other-expenses", False),
        ]
        for name, slug, is_bazar in categories:
            ExpenseCategory.objects.get_or_create(
                slug=slug, defaults={"name": name, "is_bazar": is_bazar}
            )
        self.stdout.write(self.style.SUCCESS("Expense categories ready."))

        # 3. Seed Global Dining Settings
        DiningSettings.get_solo()
        self.stdout.write(self.style.SUCCESS("Dining settings singleton ready."))

        # 4. Initial Super Admin Account
        username = options["admin_username"]
        email = options["admin_email"]
        password = options["admin_password"]

        admin_user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "full_name": "NITER Super Administrator",
                "role": User.Role.SUPER_ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password(password)
            admin_user.save(update_fields=["password"])
            self.stdout.write(
                self.style.SUCCESS(
                    f"Created Super Admin '{username}' ({email}). Change default password in production!"
                )
            )
        else:
            self.stdout.write(f"Super Admin '{username}' already exists.")
