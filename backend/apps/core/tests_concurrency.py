"""
Concurrent QR scan test.

Fires several simultaneous verification requests for the SAME token from separate
threads (each with its own DB connection). Exactly one must succeed; the rest must be
rejected, and only one MealRecord may exist.

Real row locking (SELECT ... FOR UPDATE) needs MySQL/InnoDB. SQLite has no row locks
and serializes writers differently, so this test is skipped unless running on MySQL:

    backend\\.venv\\Scripts\\python.exe backend\\manage.py test apps.core.tests_concurrency
"""
import threading
import unittest
from datetime import time, timedelta

from django.db import connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.core.crypto import decrypt_token
from apps.core.models import DiningSettings
from apps.meals.models import MealRecord, MealRequest
from apps.meals.services import approve_meal_request
from apps.menus.models import MealType
from apps.qr_verification.models import MealToken, MealVerificationLog
from apps.qr_verification.services import verify_qr_token
from apps.students.models import Batch, Student

PARALLEL_SCANS = 8


@unittest.skipUnless(connection.vendor == "mysql", "Row-locking concurrency test requires MySQL/InnoDB.")
class ConcurrentQRScanTests(TransactionTestCase):
    def setUp(self):
        settings_obj = DiningSettings.get_solo()
        settings_obj.qr_grace_minutes_before = 3000
        settings_obj.save()

        self.lunch = MealType.objects.create(
            code=MealType.Code.LUNCH,
            name="Lunch",
            request_cutoff_time=time(9, 0),
            service_start_time=time(12, 30),
            service_end_time=time(15, 0),
        )
        self.manager = User.objects.create_user(
            username="conc_mgr",
            email="conc_mgr@niter.edu.bd",
            password="Password@123",
            full_name="Concurrency Manager",
            role=User.Role.DINING_MANAGER,
        )
        batch = Batch.objects.create(name="Conc Batch", code="CONC-1", intake_year=2024)
        student_user = User.objects.create_user(
            username="CONC-001",
            email="conc_s@niter.edu.bd",
            password="Password@123",
            full_name="Concurrent Student",
            role=User.Role.STUDENT,
        )
        student = Student.objects.create(user=student_user, batch=batch, student_id="CONC-001")
        req = MealRequest.objects.create(
            student=student,
            meal_date=timezone.localdate() + timedelta(days=1),
            meal_type=self.lunch,
        )
        _, token = approve_meal_request(req, reviewer=self.manager)
        self.raw_token = decrypt_token(token.encrypted_token)

    def test_simultaneous_scans_confirm_exactly_one_meal(self):
        barrier = threading.Barrier(PARALLEL_SCANS)
        results = []
        lock = threading.Lock()

        def scan():
            try:
                barrier.wait(timeout=10)  # release all threads at the same instant
                ok, status_code, payload = verify_qr_token(self.raw_token, scanned_by=self.manager)
                with lock:
                    results.append((ok, status_code, payload.get("code")))
            finally:
                connections.close_all()

        threads = [threading.Thread(target=scan) for _ in range(PARALLEL_SCANS)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)

        successes = [r for r in results if r[0]]
        failures = [r for r in results if not r[0]]

        self.assertEqual(len(results), PARALLEL_SCANS)
        self.assertEqual(len(successes), 1, f"Expected exactly one success, got: {results}")
        self.assertTrue(all(code in ("ALREADY_USED", "DUPLICATE_MEAL") for _, _, code in failures))
        self.assertEqual(MealRecord.objects.count(), 1)
        self.assertEqual(MealToken.objects.get().status, MealToken.Status.USED)
        self.assertEqual(MealVerificationLog.objects.count(), PARALLEL_SCANS)
