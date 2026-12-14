from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from PIL import Image
from rest_framework.test import APITestCase

from accounts.models import User
from documents.models import DocumentRequirement, DocumentType
from notifications.models import Notification
from .models import AuditLog, DocumentRequest, ReleaseRecord, Status


@override_settings(ROOT_URLCONF="config.phone_urls")
class PhoneRoutesTests(SimpleTestCase):
    def test_phone_service_keeps_api_routes_and_hides_the_office_console(self):
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)
        self.assertEqual(self.client.get("/login/").status_code, 404)

    def test_apk_download_requires_debug(self):
        with TemporaryDirectory() as directory:
            apk = Path(directory) / "apk" / "student-records-phone.apk"
            apk.parent.mkdir()
            apk.write_bytes(b"sample APK")
            with self.settings(BASE_DIR=Path(directory), DEBUG=True, SECURE_SSL_REDIRECT=False):
                response = self.client.get("/download/")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(b"".join(response.streaming_content), b"sample APK")
                self.assertIn(apk.name, response["Content-Disposition"])
            with self.settings(BASE_DIR=Path(directory), DEBUG=False, SECURE_SSL_REDIRECT=False):
                self.assertEqual(self.client.get("/download/").status_code, 404)


class WorkflowTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("admin", email="admin@example.invalid", role="admin")
        cls.staff = User.objects.create_user("staff", email="staff@example.invalid", role="staff")
        cls.other_staff = User.objects.create_user("staff2", email="staff2@example.invalid", role="staff")
        cls.student = User.objects.create_user("student", email="student@example.invalid", first_name="Sample")
        cls.other = User.objects.create_user("other", email="other@example.invalid")
        cls.document = DocumentType.objects.create(name="Certificate", code="COE")
        cls.requirement = DocumentRequirement.objects.create(document=cls.document, name="Supporting image")

    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        config = override_settings(MEDIA_ROOT=media.name, MAX_UPLOAD_MB=1)
        config.enable()
        self.addCleanup(config.disable)

    def png(self):
        image = BytesIO()
        Image.new("RGB", (4, 4)).save(image, "PNG")
        return SimpleUploadedFile("id.png", image.getvalue())

    def submit(self, **overrides):
        self.client.force_authenticate(self.student)
        return self.client.post("/api/requests/", {
            "document": self.document.pk, "copies": 1, "purpose": "Scholarship",
            f"requirement_{self.requirement.pk}": self.png(),
            **overrides,
        }, format="multipart")

    def action(self, item, action, values=None):
        return self.client.post(f"/api/requests/{item}/{action}/", values or {}, format="json")

    def test_full_release_via_web_and_api(self):
        response = self.submit()
        self.assertEqual(response.status_code, 201, response.data)
        item = response.data["id"]
        self.assertRegex(response.data["number"], r"^DOC-\d{4}-\d{6,}$")
        self.client.force_login(self.admin)
        self.assertContains(self.client.get("/"), "Recent requests")
        self.assertContains(self.client.get(f"/requests/{item}/"), "Assign personnel")
        response = self.client.post(f"/requests/{item}/assign/", {"personnel": self.staff.pk})
        self.assertEqual(response.status_code, 302)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.action(item, "release").status_code, 400)
        self.assertEqual(self.action(item, "start-verification").status_code, 200)
        self.assertEqual(self.action(item, "approve").status_code, 400)
        self.assertEqual(self.action(item, "verify", {"requirement": self.requirement.pk, "verified": True,
                                                       "internal_remarks": "Confidential"}).status_code, 200)
        self.assertEqual(self.action(item, "approve", {"internal_remarks": "Office only"}).status_code, 200)
        self.assertEqual(self.action(item, "ready", {"instructions": "Bring a photo ID."}).status_code, 200)
        response = self.action(item, "release", {"recipient": "Sample Student", "method": "pickup"})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], Status.RELEASED)
        self.assertEqual(self.action(item, "release", {"recipient": "Another", "method": "pickup"}).status_code, 400)
        self.assertEqual(ReleaseRecord.objects.filter(request_id=item).count(), 1)
        self.client.force_authenticate(self.student)
        timeline = self.client.get(f"/api/requests/{item}/history/").data
        self.assertEqual([step["status"] for step in timeline], [
            Status.SUBMITTED, Status.VERIFYING, Status.PROCESSING, Status.READY, Status.RELEASED])
        self.assertNotIn("Office only", str(timeline))
        self.assertNotIn("Confidential", str(self.client.get(f"/api/requests/{item}/").data))
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data["count"], 5)
        self.assertEqual(self.client.post("/api/notifications/read-all/").data["count"], 5)
        self.client.force_authenticate(self.admin)
        summary = self.client.get("/api/reports/dashboard/", {"personnel": self.staff.pk}).data
        self.assertEqual(summary["completion_rate"], 100)
        self.assertEqual(summary["statuses"]["released"], 1)
        self.assertEqual(self.client.get("/api/reports/dashboard/", {"document": 999999}).data["completion_rate"], 0)
        self.assertEqual(self.client.get("/reports/").status_code, 200)
        self.assertContains(self.client.get("/reports/?export=csv"), response.data["number"])
        invalid_report = self.client.get("/reports/", {"status": "invalid", "export": "csv"})
        self.assertEqual(invalid_report.status_code, 200)
        self.assertEqual(invalid_report.context["data"]["total_requests"], 0)
        self.assertNotIn("Content-Disposition", invalid_report)

    def test_rejection_and_reassignment(self):
        item = self.submit().data["id"]
        self.client.force_authenticate(self.admin)
        for staff in (self.staff, self.other_staff):
            self.assertEqual(self.action(item, "assign", {"personnel": staff.pk}).status_code, 200)
        self.assertEqual(AuditLog.objects.filter(request_id=item, action="assigned").count(), 2)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.action(item, "start-verification").status_code, 404)
        self.client.force_authenticate(self.other_staff)
        self.assertEqual(self.action(item, "start-verification").status_code, 200)
        self.assertEqual(self.action(item, "reject", {"reason": " "}).status_code, 400)
        self.assertEqual(self.action(item, "reject", {"reason": "Image is unreadable."}).status_code, 200)
        self.assertEqual(self.action(item, "approve").status_code, 400)
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get(f"/api/requests/{item}/").data["rejection_reason"], "Image is unreadable.")
        self.assertEqual(Notification.objects.filter(recipient=self.student, title="Rejected").count(), 1)

    def test_upload_validation_and_uniqueness(self):
        self.assertEqual(self.submit(purpose="").status_code, 400)
        self.assertEqual(self.submit(copies=0).status_code, 400)
        self.assertEqual(self.submit(**{f"requirement_{self.requirement.pk}": ""}).status_code, 400)
        for name, content in (("id.png", b"invalid"), ("id.png", b"a" * (1024**2 + 1)), ("id.txt", b"invalid")):
            result = self.submit(**{f"requirement_{self.requirement.pk}": SimpleUploadedFile(name, content)})
            self.assertEqual(result.status_code, 400)
        self.assertEqual(DocumentRequest.objects.count(), 0)
        first, second = self.submit(), self.submit()
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertNotEqual(first.data["number"], second.data["number"])

    def test_role_and_attachment_isolation(self):
        response = self.submit()
        item = response.data["id"]
        file = response.data["attachments"][0]["id"]
        download = self.client.get(f"/api/attachments/{file}/download/")
        self.assertEqual(download.status_code, 200)
        self.assertTrue(download["Content-Disposition"].startswith("attachment;"))
        self.assertTrue(b"".join(download.streaming_content).startswith(b"\x89PNG"))
        self.assertEqual(self.client.get("/api/reports/dashboard/").status_code, 403)
        self.assertEqual(self.action(item, "assign", {"personnel": self.staff.pk}).status_code, 403)
        self.assertEqual(self.client.patch(f"/api/requests/{item}/", {"status": "released"}).status_code, 405)
        for user in (self.other, self.staff):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(f"/api/requests/{item}/").status_code, 404)
            self.assertEqual(self.client.get(f"/api/attachments/{file}/download/").status_code, 404)

    def test_catalog_and_inactive_document(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get("/api/documents/").data["count"], 1)
        self.assertEqual(self.client.get(f"/api/documents/{self.document.pk}/requirements/").data[0]["id"], self.requirement.pk)
        self.document.available = False
        self.document.save(update_fields=["available"])
        self.assertEqual(self.client.get("/api/documents/").data["count"], 0)
        self.assertEqual(self.submit().status_code, 400)

    def test_registration_jwt_and_logout(self):
        payload = {"username": "new_student", "password": "Long-Sample-Password-273!", "email": "new@example.invalid",
                   "first_name": "Demo", "last_name": "Student", "role": "admin", "is_staff": True,
                   "student_profile": {"student_id": "X124", "program": "Computing", "year_level": 2}}
        response = self.client.post("/api/auth/register/", payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        user = User.objects.get(username="new_student")
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertFalse(user.is_staff)
        self.assertEqual(self.client.post("/api/auth/login/", {"username": user.username, "password": "wrong"}).status_code, 401)
        tokens = self.client.post("/api/auth/login/", {"username": user.username, "password": payload["password"]}).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.get("/api/auth/profile/").data["role"], "student")
        self.assertEqual(self.client.patch("/api/auth/profile/", {"year_level": 3, "role": "admin"}, format="json").data["student_profile"]["year_level"], 3)
        self.assertEqual(self.client.post("/api/auth/logout/", {"refresh": tokens["refresh"]}).status_code, 204)
        self.client.credentials()
        self.assertEqual(self.client.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]}).status_code, 401)
