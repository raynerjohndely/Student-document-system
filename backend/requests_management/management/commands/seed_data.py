from io import BytesIO
import os

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.utils.datastructures import MultiValueDict
from PIL import Image

from accounts.models import StudentProfile, User
from documents.models import DocumentRequirement, DocumentType
from requests_management.models import DocumentRequest
from requests_management.services import act, submit

CATALOG = [
    ("COE", "Certificate of Enrollment", 2),
    ("COG", "Certificate of Grades", 3),
    ("TOR", "Transcript of Records", 5),
    ("COGRA", "Certificate of Graduation", 4),
    ("CGMC", "Certificate of Good Moral Character", 3),
]

class Command(BaseCommand):
    help = "Create editable demonstration data in a DEBUG environment."

    def handle(self, *args, **options):
        password = os.getenv("DEMO_PASSWORD", "")
        if not settings.DEBUG or len(password) < 12:
            raise CommandError("Enable DEBUG and set DEMO_PASSWORD to at least 12 characters.")
        users = {}
        for role in User.Role.values:
            username = f"demo_{role}"
            user, created = User.objects.get_or_create(username=username, defaults={
                "email": f"{username}@example.invalid", "role": role,
                "first_name": "Demo", "last_name": role.title(),
            })
            if user.role != role or user.email != f"{username}@example.invalid":
                raise CommandError(f"Existing account {username} is not a matching sample account.")
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
            users[role] = user
        student = users[User.Role.STUDENT]
        StudentProfile.objects.get_or_create(user=student, defaults={
            "student_id": "DEMO-001", "program": "Sample Computing Program", "year_level": 2,
        })
        catalog = {}
        for code, name, days in CATALOG:
            document, _ = DocumentType.objects.get_or_create(code=code, defaults={
                "name": name, "description": f"Request a copy of your {name.lower()} from the records office.",
                "guidelines": "Demonstration guideline. Confirm instructions with the records office.",
                "processing_days": days,
            })
            catalog[code] = document
            DocumentRequirement.objects.get_or_create(document=document, name="Sample identification image",
                defaults={"instructions": "Upload a synthetic image for this demonstration."})
        document = catalog["COE"]
        if not DocumentRequest.objects.filter(student=student, purpose="Capstone walkthrough sample").exists():
            image = BytesIO()
            Image.new("RGB", (16, 16), "#2563eb").save(image, "PNG")
            files = MultiValueDict({
                f"requirement_{req.pk}": [SimpleUploadedFile("demo.png", image.getvalue())]
                for req in document.requirements.filter(active=True, mandatory=True)
            })
            item = submit(student, {"document": document.pk, "copies": 1, "purpose": "Capstone walkthrough sample"}, files)
            act(users[User.Role.ADMIN], item.pk, "assign", {"personnel": users[User.Role.STAFF].pk})
        self.stdout.write(self.style.SUCCESS("Sample accounts: demo_admin, demo_staff, demo_student."))
