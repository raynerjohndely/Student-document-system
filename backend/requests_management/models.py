from django.conf import settings
from django.db import models
from documents.models import DocumentRequirement, DocumentType

USER = settings.AUTH_USER_MODEL

class Status(models.TextChoices):
    SUBMITTED = "submitted", "Submitted"
    VERIFYING = "under_verification", "Under Verification"
    PROCESSING = "for_processing", "For Processing"
    READY = "ready_for_release", "Ready for Release"
    RELEASED = "released", "Released"
    REJECTED = "rejected", "Rejected"

FINAL = (Status.RELEASED, Status.REJECTED)

class DocumentRequest(models.Model):
    number = models.CharField(max_length=40, unique=True, null=True)
    student = models.ForeignKey(USER, models.PROTECT, related_name="document_requests")
    document = models.ForeignKey(DocumentType, models.PROTECT)
    copies = models.PositiveSmallIntegerField()
    purpose = models.CharField(max_length=500)
    remarks = models.TextField(blank=True)
    status = models.CharField(max_length=24, choices=Status, default=Status.SUBMITTED, db_index=True)
    assigned_to = models.ForeignKey(USER, models.PROTECT, null=True, blank=True, related_name="assigned_requests")
    submitted_at = models.DateTimeField(auto_now_add=True, db_index=True)
    release_instructions = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-submitted_at", "-pk"]
        constraints = [models.CheckConstraint(condition=models.Q(copies__gte=1, copies__lte=30), name="request_copies_range")]

    def __str__(self):
        return self.number or f"Request {self.pk}"

class RequestAttachment(models.Model):
    request = models.ForeignKey(DocumentRequest, models.PROTECT, related_name="attachments")
    requirement = models.ForeignKey(DocumentRequirement, models.PROTECT)
    file = models.FileField(upload_to="requests/%Y/%m/")
    original_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

class RequestVerification(models.Model):
    request = models.ForeignKey(DocumentRequest, models.PROTECT, related_name="verifications")
    requirement = models.ForeignKey(DocumentRequirement, models.PROTECT)
    name = models.CharField(max_length=150)
    instructions = models.TextField(blank=True)
    mandatory = models.BooleanField()
    reviewer = models.ForeignKey(USER, models.PROTECT, null=True)
    verified = models.BooleanField(null=True)
    remarks = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["request", "requirement"], name="unique_request_requirement")]

class StaffAssignment(models.Model):
    request = models.ForeignKey(DocumentRequest, models.PROTECT, related_name="assignments")
    personnel = models.ForeignKey(USER, models.PROTECT, related_name="+")
    assigned_by = models.ForeignKey(USER, models.PROTECT, related_name="+")
    assigned_at = models.DateTimeField(auto_now_add=True)
    remarks = models.TextField(blank=True)

class RequestHistory(models.Model):
    request = models.ForeignKey(DocumentRequest, models.PROTECT, related_name="history")
    actor = models.ForeignKey(USER, models.PROTECT)
    previous = models.CharField(max_length=24, choices=Status, blank=True)
    status = models.CharField(max_length=24, choices=Status)
    remarks = models.TextField(blank=True)
    internal_remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]

class ReleaseRecord(models.Model):
    class Method(models.TextChoices):
        PICKUP = "pickup", "Personal pickup"
        REPRESENTATIVE = "representative", "Authorized representative"
        OTHER = "other", "Other approved method"

    request = models.OneToOneField(DocumentRequest, models.PROTECT, related_name="release")
    recipient = models.CharField(max_length=150)
    released_at = models.DateTimeField()
    method = models.CharField(max_length=20, choices=Method)
    remarks = models.TextField(blank=True)
    personnel = models.ForeignKey(USER, models.PROTECT)

class AuditLog(models.Model):
    actor = models.ForeignKey(USER, models.PROTECT)
    request = models.ForeignKey(DocumentRequest, models.PROTECT, null=True, blank=True)
    action = models.CharField(max_length=80)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
