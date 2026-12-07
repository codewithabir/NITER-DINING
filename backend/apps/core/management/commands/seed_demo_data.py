"""
Development-only demo data seeder for NITER DINING.
Clearly separated from `bootstrap_niter_dining` (which seeds production reference data).
"""
from datetime import timedelta
from decimal import Decimal

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.core.models import Announcement
from apps.finance.models import ExpenseCategory
from apps.finance.services import create_expense_with_items, record_student_deposit
from apps.meals.models import MealRecord, MealRequest
from apps.meals.services import approve_meal_request
from apps.menus.models import MealType, Menu, MenuItem
from apps.students.models import Batch, Student


class Command(BaseCommand):
    help = "Populate realistic development sample data for NITER DINING."

    @transaction.atomic
    def handle(self, *args, **options):
        call_command("bootstrap_niter_dining")

        admin = User.objects.get(username="admin")

        # 1. Demo Staff Accounts
        staff_specs = [
            ("manager", "manager@niter.edu.bd", "Rafiqul Islam (Demo)", User.Role.DINING_MANAGER),
            ("accountant", "accountant@niter.edu.bd", "Nusrat Jahan (Demo)", User.Role.ACCOUNTANT),
            ("meal_mgr", "mealmgr@niter.edu.bd", "Kamrul Hasan (Demo)", User.Role.MEAL_MANAGER),
        ]
        for uname, email, full_name, role in staff_specs:
            u, created = User.objects.get_or_create(
                username=uname,
                defaults={"email": email, "full_name": full_name, "role": role},
            )
            if created:
                u.set_password("Demo@12345")
                u.save(update_fields=["password"])

        manager = User.objects.get(username="manager")
        accountant = User.objects.get(username="accountant")

        # 2. Demo Batches
        batch_specs = [
            ("12th Batch — Textile Engineering", "TE-12", "Textile Engineering", 2022),
            ("13th Batch — Computer Science & Engineering", "CSE-13", "CSE", 2023),
            ("14th Batch — Industrial & Production Engineering", "IPE-14", "IPE", 2024),
        ]
        batches = []
        for name, code, dept, year in batch_specs:
            b, _ = Batch.objects.get_or_create(
                code=code, defaults={"name": name, "department": dept, "intake_year": year}
            )
            batches.append(b)

        # 3. Demo Students
        student_specs = [
            ("NITER-22-001", "Tanvir Ahmed", "tanvir@niter.edu.bd", batches[0], "301"),
            ("NITER-22-002", "Sadia Afrin", "sadia@niter.edu.bd", batches[0], "204"),
            ("NITER-23-010", "Mehedi Hasan", "mehedi@niter.edu.bd", batches[1], "412"),
            ("NITER-23-011", "Farhana Yasmin", "farhana@niter.edu.bd", batches[1], "215"),
            ("NITER-24-021", "Rakibul Islam", "rakib@niter.edu.bd", batches[2], "108"),
        ]
        students = []
        for sid, full_name, email, batch, room in student_specs:
            user, created = User.objects.get_or_create(
                username=sid,
                defaults={
                    "email": email,
                    "full_name": full_name,
                    "role": User.Role.STUDENT,
                },
            )
            if created:
                user.set_password("Student@123")
                user.save(update_fields=["password"])
            st, _ = Student.objects.get_or_create(
                student_id=sid,
                defaults={
                    "user": user,
                    "batch": batch,
                    "room_number": room,
                    "hall_name": "NITER Main Hall",
                    "dining_active": True,
                },
            )
            students.append(st)

        # 4. Published Menus (Today & Tomorrow)
        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)
        lunch = MealType.objects.get(code=MealType.Code.LUNCH)
        dinner = MealType.objects.get(code=MealType.Code.DINNER)

        menu_specs = [
            (today, lunch, "Regular Hall Lunch", ["Steamed Miniket Rice", "Rui Fish Curry", "Thick Masoor Dal", "Mixed Seasonal Vegetables"]),
            (today, dinner, "Nutritious Hall Dinner", ["Steamed Rice", "Broiler Chicken Bhuna", "Egg Bhorta", "Dal"]),
            (tomorrow, lunch, "Special Friday Feast", ["Basmati Polao", "Chicken Roast", "Beef Rezala", "Borhani & Salad"]),
            (tomorrow, dinner, "Light Evening Dinner", ["Steamed Rice", "Pangas Fish Dopiaza", "Potato Mash", "Dal"]),
        ]
        for mdate, mtype, title, dish_names in menu_specs:
            menu, created = Menu.objects.get_or_create(
                meal_date=mdate,
                meal_type=mtype,
                defaults={"title": title, "is_published": True, "created_by": manager},
            )
            if created:
                MenuItem.objects.bulk_create(
                    [MenuItem(menu=menu, item_name=d, sort_order=i) for i, d in enumerate(dish_names)]
                )

        # 5. Sample Deposits (only if student has no deposits yet)
        for idx, st in enumerate(students):
            if not st.deposits.exists():
                record_student_deposit(
                    student=st,
                    amount=Decimal("2500.00") + Decimal(idx * 250),
                    payment_method="MFS" if idx % 2 == 0 else "CASH",
                    reference_no=f"DEMO-TRX-{1001 + idx}",
                    deposit_date=today - timedelta(days=3),
                    notes="Demo initial monthly dining advance",
                    recorded_by=accountant,
                )

        # 6. Sample Bazar Expenses
        rice_cat = ExpenseCategory.objects.get(slug="rice")
        fish_cat = ExpenseCategory.objects.get(slug="fish")
        veg_cat = ExpenseCategory.objects.get(slug="vegetables")

        if not ExpenseCategory.objects.filter(expenses__isnull=False).exists():
            create_expense_with_items(
                category=rice_cat,
                expense_date=today - timedelta(days=2),
                description="[DEMO] Weekly Miniket rice purchase",
                items=[{"item_name": "Miniket Rice", "quantity": "50", "unit": "kg", "unit_price": "72.00"}],
                entered_by=accountant,
            )
            create_expense_with_items(
                category=fish_cat,
                expense_date=today - timedelta(days=1),
                description="[DEMO] Fresh Rui fish from Savar bazar",
                items=[{"item_name": "Rui Fish", "quantity": "15", "unit": "kg", "unit_price": "320.00"}],
                entered_by=accountant,
            )
            create_expense_with_items(
                category=veg_cat,
                expense_date=today,
                description="[DEMO] Today's morning vegetables",
                items=[
                    {"item_name": "Potato", "quantity": "20", "unit": "kg", "unit_price": "45.00"},
                    {"item_name": "Onion", "quantity": "10", "unit": "kg", "unit_price": "85.00"},
                ],
                entered_by=accountant,
            )

        # 7. Sample Confirmed Meals (past 3 days) + Approved Tomorrow Request with Active QR
        for day_offset in (1, 2, 3):
            d = today - timedelta(days=day_offset)
            for st in students[:4]:
                MealRecord.objects.get_or_create(
                    student=st,
                    meal_date=d,
                    meal_type=lunch,
                    defaults={
                        "verification_method": MealRecord.VerificationMethod.QR_SCAN,
                        "verified_by": manager,
                    },
                )
                MealRecord.objects.get_or_create(
                    student=st,
                    meal_date=d,
                    meal_type=dinner,
                    defaults={
                        "verification_method": MealRecord.VerificationMethod.QR_SCAN,
                        "verified_by": manager,
                    },
                )

        # Create an approved request with an active QR for Student 1 tomorrow
        req, created = MealRequest.objects.get_or_create(
            student=students[0],
            meal_date=tomorrow,
            meal_type=lunch,
            defaults={"status": MealRequest.Status.PENDING},
        )
        if created or req.status == MealRequest.Status.PENDING:
            approve_meal_request(req, reviewer=manager)

        # Create a pending request for Student 2 tomorrow
        MealRequest.objects.get_or_create(
            student=students[1],
            meal_date=tomorrow,
            meal_type=dinner,
            defaults={"status": MealRequest.Status.PENDING},
        )

        # 8. Sample Announcement
        Announcement.objects.get_or_create(
            title="Welcome to NITER DINING Digital Portal",
            defaults={
                "body": "Please submit your Lunch and Dinner requests before the daily cutoff and present your Active QR code at the dining counter.",
                "priority": Announcement.Priority.IMPORTANT,
                "posted_by": admin,
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Demo data seeded! Logins:\n"
                "  Super Admin : admin / Admin@12345\n"
                "  Manager     : manager / Demo@12345\n"
                "  Accountant  : accountant / Demo@12345\n"
                "  Student     : NITER-22-001 / Student@123"
            )
        )
