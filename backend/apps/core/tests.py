"""
Phase 7 Automated Security, Concurrency, QR Verification & Financial Test Suite
for NITER DINING.
"""
from datetime import time, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.core.crypto import decrypt_token
from apps.core.models import DiningSettings
from apps.finance.models import ExpenseCategory, MonthlyFinancialSummary, StudentTransaction
from apps.finance.services import (
    calculate_monthly_metrics,
    create_expense_with_items,
    finalize_monthly_financials,
    get_student_balance,
    record_student_deposit,
)
from apps.meals.models import MealRecord, MealRequest
from apps.meals.services import (
    approve_meal_request,
    create_manual_meal_entry,
    create_student_meal_request,
)
from apps.menus.models import MealType
from apps.qr_verification.models import MealToken, MealVerificationLog
from apps.qr_verification.services import verify_qr_token
from apps.students.models import Batch, Student


class NiterDiningSecurityAndFinanceTests(TestCase):
    def setUp(self):
        DiningSettings.get_solo()
        self.lunch = MealType.objects.create(
            code=MealType.Code.LUNCH,
            name="Lunch",
            request_cutoff_time=time(9, 0),
            service_start_time=time(12, 30),
            service_end_time=time(15, 0),
        )
        self.dinner = MealType.objects.create(
            code=MealType.Code.DINNER,
            name="Dinner",
            request_cutoff_time=time(16, 0),
            service_start_time=time(20, 0),
            service_end_time=time(22, 30),
        )
        self.rice_cat = ExpenseCategory.objects.create(
            name="Rice", slug="rice", is_bazar=True
        )
        self.gas_cat = ExpenseCategory.objects.create(
            name="Gas", slug="gas", is_bazar=False
        )

        self.super_admin = User.objects.create_user(
            username="superadmin",
            email="super@niter.edu.bd",
            password="Password@123",
            full_name="Super Admin",
            role=User.Role.SUPER_ADMIN,
        )
        self.manager = User.objects.create_user(
            username="manager1",
            email="manager@niter.edu.bd",
            password="Password@123",
            full_name="Dining Manager",
            role=User.Role.DINING_MANAGER,
        )
        self.accountant = User.objects.create_user(
            username="acc1",
            email="acc@niter.edu.bd",
            password="Password@123",
            full_name="Accountant",
            role=User.Role.ACCOUNTANT,
        )

        self.batch = Batch.objects.create(
            name="13th Batch CSE", code="CSE-13", department="CSE", intake_year=2023
        )
        self.student_user_1 = User.objects.create_user(
            username="NITER-23-001",
            email="s1@niter.edu.bd",
            password="Password@123",
            full_name="Student One",
            role=User.Role.STUDENT,
        )
        self.student_1 = Student.objects.create(
            user=self.student_user_1,
            batch=self.batch,
            student_id="NITER-23-001",
        )
        self.student_user_2 = User.objects.create_user(
            username="NITER-23-002",
            email="s2@niter.edu.bd",
            password="Password@123",
            full_name="Student Two",
            role=User.Role.STUDENT,
        )
        self.student_2 = Student.objects.create(
            user=self.student_user_2,
            batch=self.batch,
            student_id="NITER-23-002",
        )

        self.client = APIClient()

    def _auth_as(self, user):
        self.client.force_authenticate(user=user)

    def test_rbac_blocks_student_from_admin_and_manager_endpoints(self):
        self._auth_as(self.student_user_1)
        self.assertEqual(self.client.get("/api/v1/admin/students/").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/deposits/").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/settings/").status_code, 403)
        self.assertEqual(
            self.client.post("/api/v1/manager/verify-qr/", {"token": "abc"}).status_code,
            403,
        )
        # Accountant cannot change Super Admin settings
        self._auth_as(self.accountant)
        self.assertEqual(self.client.get("/api/v1/admin/settings/").status_code, 403)

    def test_qr_token_generation_single_use_replay_and_expiry(self):
        # Widen the pre-service grace window so tomorrow's token is scannable right now
        DiningSettings.objects.filter(pk=1).update(qr_grace_minutes_before=3000)
        tomorrow = timezone.localdate() + timedelta(days=1)
        req = create_student_meal_request(
            student=self.student_1, meal_date=tomorrow, meal_type=self.lunch
        )
        # Duplicate request for same student/date/meal_type must fail
        with self.assertRaises(ValidationError):
            create_student_meal_request(
                student=self.student_1, meal_date=tomorrow, meal_type=self.lunch
            )

        # Approve & issue opaque token
        _, token_obj = approve_meal_request(req, reviewer=self.manager)
        raw_token = decrypt_token(token_obj.encrypted_token)

        # QR payload must never expose student PII
        self.assertNotIn(self.student_1.student_id, raw_token)
        self.assertNotIn(self.student_user_1.full_name, raw_token)

        # Student 2 must NEVER see Student 1's active QR
        self._auth_as(self.student_user_2)
        res_other = self.client.get("/api/v1/student/active-qr/")
        self.assertEqual(res_other.status_code, 200)
        self.assertEqual(len(res_other.data["active_qrs"]), 0)

        # First valid scan succeeds and confirms meal
        ok, status_code, payload = verify_qr_token(raw_token, scanned_by=self.manager)
        self.assertTrue(ok)
        self.assertEqual(status_code, 200)
        self.assertEqual(payload["student_id"], self.student_1.student_id)
        self.assertEqual(MealRecord.objects.count(), 1)

        # Second scan (replay / duplicate) MUST fail with 409 ALREADY_USED
        ok2, status_code2, payload2 = verify_qr_token(raw_token, scanned_by=self.manager)
        self.assertFalse(ok2)
        self.assertEqual(status_code2, 409)
        self.assertEqual(payload2["code"], "ALREADY_USED")
        self.assertEqual(MealRecord.objects.count(), 1)

        # Expired token test
        req2 = create_student_meal_request(
            student=self.student_2, meal_date=tomorrow, meal_type=self.lunch
        )
        _, token2 = approve_meal_request(req2, reviewer=self.manager)
        raw_token2 = decrypt_token(token2.encrypted_token)
        token2.expires_at = timezone.now() - timedelta(minutes=5)
        token2.save(update_fields=["expires_at"])

        ok_exp, code_exp, payload_exp = verify_qr_token(
            raw_token2, scanned_by=self.manager
        )
        self.assertFalse(ok_exp)
        self.assertEqual(code_exp, 400)
        self.assertEqual(payload_exp["code"], "EXPIRED")

        # Invalid token test
        ok_inv, code_inv, payload_inv = verify_qr_token(
            "totally-fake-token", scanned_by=self.manager
        )
        self.assertFalse(ok_inv)
        self.assertEqual(code_inv, 400)
        self.assertEqual(payload_inv["code"], "INVALID_TOKEN")

        # All 4 verification attempts must be logged
        self.assertEqual(MealVerificationLog.objects.count(), 4)

    def test_qr_scan_rejected_before_service_window_opens(self):
        # Default grace (30 min) means a meal 3 days out is not scannable yet
        future = timezone.localdate() + timedelta(days=3)
        req = MealRequest.objects.create(
            student=self.student_1, meal_date=future, meal_type=self.dinner
        )
        _, token = approve_meal_request(req, reviewer=self.manager)
        raw = decrypt_token(token.encrypted_token)

        ok, status_code, payload = verify_qr_token(raw, scanned_by=self.manager)
        self.assertFalse(ok)
        self.assertEqual(status_code, 400)
        self.assertEqual(payload["code"], "NOT_YET_VALID")
        self.assertEqual(MealRecord.objects.count(), 0)
        token.refresh_from_db()
        # Token must remain ACTIVE so it can still be used during service
        self.assertEqual(token.status, MealToken.Status.ACTIVE)

    def test_manual_meal_entry_prevents_duplicate_and_logs_audit(self):
        today = timezone.localdate()
        rec = create_manual_meal_entry(
            student=self.student_1,
            meal_date=today,
            meal_type=self.lunch,
            reason="Student phone battery died at counter",
            manager=self.manager,
        )
        self.assertEqual(rec.verification_method, MealRecord.VerificationMethod.MANUAL_ENTRY)
        self.assertEqual(rec.verified_by, self.manager)

        # Duplicate manual entry for same slot must be blocked
        with self.assertRaises(ValidationError):
            create_manual_meal_entry(
                student=self.student_1,
                meal_date=today,
                meal_type=self.lunch,
                reason="Duplicate attempt",
                manager=self.manager,
            )
        self.assertTrue(
            AuditLog.objects.filter(action="MANUAL_MEAL_ENTRY", target_id=str(rec.pk)).exists()
        )

    def test_financial_meal_rate_ledger_balance_and_immutable_finalization(self):
        year, month = 2026, 11
        d1 = timezone.datetime(year, month, 5).date()
        d2 = timezone.datetime(year, month, 6).date()

        # 1. Record student deposits (prepaid credits — NOT dining revenue)
        record_student_deposit(
            student=self.student_1,
            amount=Decimal("1000.00"),
            payment_method="CASH",
            reference_no="R-1",
            deposit_date=d1,
            notes="Advance",
            recorded_by=self.accountant,
        )
        record_student_deposit(
            student=self.student_2,
            amount=Decimal("500.00"),
            payment_method="MFS",
            reference_no="MFS-2",
            deposit_date=d1,
            notes="Advance",
            recorded_by=self.accountant,
        )
        self.assertEqual(get_student_balance(self.student_1), Decimal("1000.00"))

        # 2. Record itemized expenses: 240.00 (Bazar) + 60.00 (Gas) = 300.00 total
        create_expense_with_items(
            category=self.rice_cat,
            expense_date=d1,
            description="Rice",
            items=[{"item_name": "Rice", "quantity": "4", "unit": "kg", "unit_price": "60.00"}],
            entered_by=self.accountant,
        )
        create_expense_with_items(
            category=self.gas_cat,
            expense_date=d2,
            description="Gas",
            items=[{"item_name": "Cylinder", "quantity": "1", "unit": "unit", "unit_price": "60.00"}],
            entered_by=self.accountant,
        )

        # 3. Confirmed meals: Student 1 has 4 meals, Student 2 has 2 meals = 6 confirmed meals
        # Also add an UNVERIFIED PENDING request (must NOT count!)
        MealRequest.objects.create(
            student=self.student_2,
            meal_date=timezone.datetime(year, month, 7).date(),
            meal_type=self.lunch,
            status=MealRequest.Status.PENDING,
        )
        for day in (5, 6):
            dt = timezone.datetime(year, month, day).date()
            MealRecord.objects.create(
                student=self.student_1,
                meal_date=dt,
                meal_type=self.lunch,
                verification_method=MealRecord.VerificationMethod.QR_SCAN,
                verified_by=self.manager,
            )
            MealRecord.objects.create(
                student=self.student_1,
                meal_date=dt,
                meal_type=self.dinner,
                verification_method=MealRecord.VerificationMethod.QR_SCAN,
                verified_by=self.manager,
            )
        for mtype in (self.lunch, self.dinner):
            MealRecord.objects.create(
                student=self.student_2,
                meal_date=d1,
                meal_type=mtype,
                verification_method=MealRecord.VerificationMethod.QR_SCAN,
                verified_by=self.manager,
            )

        # Meal Rate = 300.00 / 6 = 50.00
        metrics = calculate_monthly_metrics(year, month)
        self.assertEqual(metrics["total_confirmed_meals"], 6)
        self.assertEqual(Decimal(metrics["meal_rate"]), Decimal("50.00"))

        # 4. Finalize month: Student 1 debited 4*50 = 200, Student 2 debited 2*50 = 100
        summary = finalize_monthly_financials(year=year, month=month, actor=self.accountant)
        self.assertTrue(summary.is_finalized)
        self.assertEqual(summary.meal_rate, Decimal("50.00"))
        self.assertEqual(summary.total_allocated_charges, Decimal("300.00"))
        self.assertEqual(summary.surplus_or_deficit, Decimal("0.00"))
        self.assertEqual(summary.total_deposits, Decimal("1500.00"))

        # Verify ledger balances
        self.assertEqual(get_student_balance(self.student_1), Decimal("800.00"))
        self.assertEqual(get_student_balance(self.student_2), Decimal("400.00"))

        # Re-finalization and retroactive expense edits must be blocked
        with self.assertRaises(ValidationError):
            finalize_monthly_financials(year=year, month=month, actor=self.accountant)
        with self.assertRaises(ValidationError):
            create_expense_with_items(
                category=self.rice_cat,
                expense_date=d1,
                description="Late edit",
                items=[{"item_name": "Salt", "quantity": "1", "unit": "kg", "unit_price": "40.00"}],
                entered_by=self.accountant,
            )

        self.assertTrue(
            AuditLog.objects.filter(action="FINALIZE_MONTHLY_FINANCIALS").exists()
        )
