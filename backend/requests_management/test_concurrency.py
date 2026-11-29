from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.core.exceptions import ValidationError
from django.db import connections
from django.test import Client, TransactionTestCase
from django.utils.datastructures import MultiValueDict

from accounts.models import User
from documents.models import DocumentType
from .models import ReleaseRecord, Status
from .services import act, submit

class ConcurrentWorkflowTests(TransactionTestCase):
    def setUp(self):
        self.student = User.objects.create_user("student", email="student@example.invalid")
        self.admin = User.objects.create_user("admin", email="admin@example.invalid", role="admin")
        self.staff = User.objects.create_user("staff", email="staff@example.invalid", role="staff")
        self.document = DocumentType.objects.create(code="COE", name="Certificate")

    def create_request(self):
        return submit(self.student, {"document": self.document.pk, "copies": 1, "purpose": "Sample"}, MultiValueDict())

    def race(self, operation):
        barrier = Barrier(2)

        def run():
            try:
                barrier.wait(timeout=10)
                return operation()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(run) for _ in range(2)]
            return [future.result(timeout=20) for future in futures]

    def test_concurrent_requests_receive_unique_numbers(self):
        first, second = self.race(self.create_request)
        self.assertNotEqual(first.number, second.number)

    def test_concurrent_release_creates_one_transaction(self):
        item = self.create_request()
        act(self.admin, item.id, "assign", {"personnel": self.staff.pk})
        act(self.staff, item.id, "start-verification", {})
        act(self.staff, item.id, "approve", {})
        act(self.staff, item.id, "ready", {"instructions": "Bring identification."})

        def release():
            try:
                act(self.staff, item.id, "release", {"recipient": "Sample Student", "method": "pickup"})
                return True
            except ValidationError:
                return False

        self.assertCountEqual(self.race(release), [True, False])
        self.assertEqual(ReleaseRecord.objects.filter(request=item).count(), 1)
        item.refresh_from_db()
        self.assertEqual(item.status, Status.RELEASED)

    def test_web_assignment_requires_csrf(self):
        item = self.create_request()
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.admin)
        result = browser.post(f"/requests/{item.pk}/assign/", {"personnel": self.staff.pk})
        self.assertEqual(result.status_code, 403)
        item.refresh_from_db()
        self.assertIsNone(item.assigned_to_id)
