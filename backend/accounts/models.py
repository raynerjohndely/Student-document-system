from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        STAFF = "staff", "Records personnel"
        STUDENT = "student", "Student"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=12, choices=Role, default=Role.STUDENT)
    contact_number = models.CharField(max_length=30, blank=True)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.PROTECT, related_name="student_profile")
    student_id = models.CharField(max_length=40, unique=True)
    program = models.CharField(max_length=150)
    year_level = models.PositiveSmallIntegerField()
