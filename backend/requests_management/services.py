import warnings
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from PIL import Image
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from accounts.models import User
from documents.models import DocumentType
from notifications.models import Notification
from .models import (
    FINAL, AuditLog, DocumentRequest, ReleaseRecord, RequestAttachment,
    RequestHistory, RequestVerification, StaffAssignment, Status,
)

def visible_requests(user):
    items = DocumentRequest.objects.select_related("student", "document", "assigned_to")
    if user.role == User.Role.ADMIN:
        return items
    if user.role == User.Role.STAFF:
        return items.filter(assigned_to=user)
    return items.filter(student=user)

def audit(actor, action, item=None, details=""):
    AuditLog.objects.create(actor=actor, action=action, request=item, details=details)

def notify(user, item, title, message):
    Notification.objects.create(recipient=user, request=item, title=title, message=message)

def record(item, actor, previous="", remarks="", internal=""):
    RequestHistory.objects.create(request=item, actor=actor, previous=previous,
                                  status=item.status, remarks=remarks, internal_remarks=internal)
    audit(actor, item.status, item, internal)
    notify(item.student, item, item.get_status_display(), f"{item.number} · {remarks or item.get_status_display()}")

def validate_file(upload):
    extension = Path(upload.name).suffix.lower()
    if extension not in (".pdf", ".jpg", ".jpeg", ".png") or not 0 < upload.size <= settings.MAX_UPLOAD_MB * 1024**2:
        raise ValidationError(f"Upload a PDF, JPEG or PNG up to {settings.MAX_UPLOAD_MB} MB.")
    try:
        if extension == ".pdf":
            if upload.read(5) != b"%PDF-":
                raise ValueError()
            upload.seek(0)
            pdf = PdfReader(upload, strict=True)
            if pdf.is_encrypted or not len(pdf.pages):
                raise ValueError()
        else:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(upload) as image:
                    if image.format != ("PNG" if extension == ".png" else "JPEG"):
                        raise ValueError()
                    image.verify()
    except (ValueError, OSError, SyntaxError, PyPdfError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise ValidationError("The attachment is damaged, encrypted or mismatches its extension.") from error
    finally:
        upload.seek(0)
    return extension

def store_attachments(item, entries, stored):
    for requirement, upload, extension in entries:
        attachment = RequestAttachment(request=item, requirement_id=requirement, original_name=upload.name[:255])
        attachment.file.save(f"{uuid4().hex}{extension}", upload, save=False)
        stored.append((attachment.file.storage, attachment.file.name))
        attachment.save()

def attachment_entries(files, allowed):
    limit = settings.MAX_UPLOAD_TOTAL_BYTES
    if limit is not None and sum(upload.size for _, uploads in files.lists() for upload in uploads) > limit:
        raise ValidationError("Attachments must total no more than 4 MiB per submission.")
    entries = []
    field_ids = {f"requirement_{identifier}": identifier for identifier in allowed}
    for key, uploads in files.lists():
        if key not in field_ids:
            raise ValidationError("An uploaded file has an invalid requirement.")
        entries.extend((field_ids[key], upload, validate_file(upload)) for upload in uploads)
    return entries

def submit(student, values, files):
    if student.role != User.Role.STUDENT:
        raise PermissionDenied()
    stored = []
    try:
        with transaction.atomic():
            document = DocumentType.objects.select_for_update().filter(pk=values["document"], active=True, available=True).first()
            if document is None:
                raise ValidationError("This document is unavailable.")
            requirements = list(document.requirements.filter(active=True))
            entries = attachment_entries(files, {req.pk for req in requirements})
            missing = {req.pk for req in requirements if req.mandatory} - {entry[0] for entry in entries}
            if missing:
                raise ValidationError("Attach a file for each mandatory requirement.")
            item = DocumentRequest.objects.create(student=student, document=document,
                copies=values["copies"], purpose=values["purpose"], remarks=values.get("remarks", ""))
            item.number = f"DOC-{timezone.localtime(item.submitted_at).year}-{item.pk:06d}"
            item.save(update_fields=["number"])
            RequestVerification.objects.bulk_create([
                RequestVerification(request=item, requirement=req, name=req.name, instructions=req.instructions,
                                    mandatory=req.mandatory) for req in requirements
            ])
            store_attachments(item, entries, stored)
            record(item, student, remarks="Your request was submitted.")
        return item
    except Exception:
        for storage, name in stored:
            storage.delete(name)
        raise

def upload_more(actor, pk, files):
    stored = []
    try:
        with transaction.atomic():
            item = DocumentRequest.objects.select_for_update().filter(pk=pk, student=actor).first()
            if actor.role != User.Role.STUDENT or item is None:
                raise PermissionDenied()
            if item.status != Status.SUBMITTED:
                raise ValidationError("Attachments can only be added before verification begins.")
            entries = attachment_entries(files, set(item.verifications.values_list("requirement_id", flat=True)))
            if not entries:
                raise ValidationError("Choose at least one attachment.")
            store_attachments(item, entries, stored)
            audit(actor, "attachments_added", item)
    except Exception:
        for storage, name in stored:
            storage.delete(name)
        raise

TRANSITIONS = {
    "start-verification": (Status.SUBMITTED, Status.VERIFYING),
    "approve": (Status.VERIFYING, Status.PROCESSING),
    "reject": (Status.VERIFYING, Status.REJECTED),
    "ready": (Status.PROCESSING, Status.READY),
    "release": (Status.READY, Status.RELEASED),
}

@transaction.atomic
def act(actor, pk, action, values):
    item = DocumentRequest.objects.select_for_update().get(pk=pk)
    if action == "assign":
        if actor.role != User.Role.ADMIN:
            raise PermissionDenied()
        if item.status in FINAL:
            raise ValidationError("Closed requests cannot be reassigned.")
        staff = User.objects.select_for_update().filter(pk=values["personnel"], role=User.Role.STAFF, is_active=True).first()
        if staff is None:
            raise ValidationError("Choose active records personnel.")
        item.assigned_to = staff
        item.save(update_fields=["assigned_to"])
        StaffAssignment.objects.create(request=item, personnel=staff, assigned_by=actor, remarks=values.get("remarks", ""))
        audit(actor, "assigned", item, f"Personnel {staff.pk}. {values.get('remarks', '')}")
        notify(staff, item, "New assignment", f"{item.number} was assigned to you.")
        return item
    if actor.role != User.Role.STAFF or item.assigned_to_id != actor.pk:
        raise PermissionDenied()
    if action == "verify":
        if item.status != Status.VERIFYING:
            raise ValidationError("Start verification before reviewing requirements.")
        entry = item.verifications.filter(requirement_id=values["requirement"]).first()
        if entry is None:
            raise ValidationError("Choose a requirement from this request.")
        if values["verified"] and not item.attachments.filter(requirement_id=entry.requirement_id).exists():
            raise ValidationError("A supporting attachment is required to verify this item.")
        entry.verified = values["verified"]
        entry.reviewer = actor
        entry.remarks = values.get("internal_remarks", "")
        entry.reviewed_at = timezone.now()
        entry.save()
        audit(actor, "requirement_verified" if entry.verified else "requirement_deficient", item,
              f"{entry.name}. {entry.remarks}")
        return item
    previous, target = TRANSITIONS[action]
    if item.status != previous:
        raise ValidationError("This action is unavailable at the current stage.")
    if action == "approve" and item.verifications.filter(mandatory=True).exclude(verified=True).exists():
        raise ValidationError("Verify all mandatory requirements before approval.")
    remarks = values.get("remarks", "")
    if action == "reject":
        item.rejection_reason = values["reason"]
        remarks = item.rejection_reason
    if action == "ready":
        item.release_instructions = values["instructions"]
        remarks = item.release_instructions
    if action == "release":
        released_at = values.get("released_at") or timezone.now()
        if not item.submitted_at <= released_at <= timezone.now():
            raise ValidationError("Release time must fall between submission and the current time.")
        ReleaseRecord.objects.create(request=item, personnel=actor, recipient=values["recipient"],
            method=values["method"], remarks=values.get("release_remarks", ""), released_at=released_at)
    item.status = target
    item.save(update_fields=["status", "release_instructions", "rejection_reason"])
    record(item, actor, previous, remarks, values.get("internal_remarks", ""))
    return item
