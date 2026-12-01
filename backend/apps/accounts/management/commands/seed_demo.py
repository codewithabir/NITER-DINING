"""Seed a realistic demo dataset for development.

Run:  python manage.py seed_demo --reset
"""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import Batch, Student
from apps.dining.models import (
    Announcement,
    DiningSetting,
    MealRequest,
    MealType,
    Menu,
    MenuItem,
)
from apps.finance.models import ExpenseCategory

User = get_user_model()

BATCHES = [("Batch 54", 2020), ("Batch 55", 2021), ("Batch 56", 2022), ("Batch 57", 2023)]
STAFF = [
    ("superadmin", "Super Admin", "super_admin", "admin12345"),
    ("manager", "Dining Manager", "manager", "manager12345"),
    ("accountant", "Accountant", "accountant", "accountant12345"),
    ("mealmanager", "Meal Manager", "meal_manager", "mealmanager12345"),
]
STUDENTS = [
    ("S2023001", "Ayesha Rahman", "Batch 57", "Textile Engineering", "2023-24"),
    ("S2023002", "Rakib Hasan", "Batch 57", "Textile Engineering", "2023-24"),
    ("S2023003", "Nusrat Jahan", "Batch 57", "Textile Engineering", "2023-24"),
    ("S2022001", "Tanvir Ahmed", "Batch 56", "Textile Engineering", "2022-23"),
    ("S2022002", "Mim Akter", "Batch 56", "Textile Engineering", "2022-23"),
    ("S2021001", "Sabbir Khan", "Batch 55", "Textile Engineering", "2021-22"),
]

MEAL_TYPES = [
    ("LUNCH", "Lunch", "12:00", "15:00"),
    ("DINNER", "Dinner", "19:00", "22:00"),
]

CATEGORIES = ["Rice", "Fish", "Meat", "Vegetables", "Oil and Spices", "Gas", "Other Expenses"]

LUNCH_ITEMS = ["Steamed rice", "Chicken curry", "Dal", "Vegetable fry", "Salad"]
DINNER_ITEMS = ["Rice", "Beef curry", "Dal", "Mixed vegetables", "Yogurt"]


class Command(BaseCommand):
    help = "Seed demo data"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing demo users/data first")

    def handle(self, *args, **options):
        if options["reset"]:
            User.objects.filter(username__in=[s[0] for s in STAFF] + [s[0] for s in STUDENTS]).delete()
            Batch.objects.all().delete()
            MealType.objects.all().delete()
            ExpenseCategory.objects.all().delete()
            self.stdout.write(self.style.WARNING("Reset previous demo data."))

        # batches
        batches = {}
        for name, year in BATCHES:
            batch, _ = Batch.objects.get_or_create(name=name, defaults={"year": year})
            batches[name] = batch

        # staff
        for username, full_name, role, password in STAFF:
            user, created = User.objects.get_or_create(username=username, defaults={"role": role, "is_staff": True})
            first, _, last = full_name.partition(" ")
            user.first_name, user.last_name = first, last
            if created:
                user.set_password(password)
            user.role = role
            user.is_staff = True
            user.save()
        superuser = User.objects.get(username="superadmin")
        superuser.is_superuser = True
        superuser.save()

        # students
        for sid, name, batch_name, dept, session in STUDENTS:
            user, created = User.objects.get_or_create(username=sid, defaults={"role": User.Role.STUDENT})
            first, _, last = name.partition(" ")
            user.first_name, user.last_name = first, last
            if created:
                user.set_password("student12345")
            user.role = User.Role.STUDENT
            user.save()
            Student.objects.get_or_create(
                student_id=sid,
                defaults={"user": user, "batch": batches[batch_name], "department": dept, "session": session, "dining_active": True},
            )

        # meal types
        for code, name, start, end in MEAL_TYPES:
            MealType.objects.get_or_create(
                code=code,
                defaults={"name": name, "service_start": start, "service_end": end, "is_active": True},
            )

        # expense categories
        for c in CATEGORIES:
            ExpenseCategory.objects.get_or_create(name=c)

        DiningSetting.get_solo()

        # menus for today and next 7 days
        today = timezone.localdate()
        lunch = MealType.objects.get(code="LUNCH")
        dinner = MealType.objects.get(code="DINNER")
        for i in range(0, 8):
            d = today + timedelta(days=i)
            for mt, items in ((lunch, LUNCH_ITEMS), (dinner, DINNER_ITEMS)):
                menu, created = Menu.objects.get_or_create(
                    date=d, meal_type=mt, defaults={"is_published": i < 6, "created_by": superuser}
                )
                if created:
                    for pos, name in enumerate(items):
                        MenuItem.objects.create(menu=menu, name=name, position=pos)

        Announcement.objects.get_or_create(
            title="Welcome to NITER DINING",
            defaults={"body": "Digital dining management is now live. Request your meals in advance and pay via the ledger.", "is_active": True},
        )

        self.stdout.write(self.style.SUCCESS("Demo data seeded."))
        self.stdout.write("Staff logins: superadmin/manager/accountant/mealmanager with password <role>12345")
        self.stdout.write("Student logins: S2023001.. with password student12345")
