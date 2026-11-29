from rest_framework import serializers
from documents.models import DocumentRequirement, DocumentType
from .models import DocumentRequest, ReleaseRecord, RequestAttachment, RequestHistory, RequestVerification

class RequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRequirement
        fields = ("id", "name", "instructions", "mandatory")

class DocumentSerializer(serializers.ModelSerializer):
    requirements = RequirementSerializer(many=True, source="active_requirements")

    class Meta:
        model = DocumentType
        fields = ("id", "name", "code", "description", "guidelines", "processing_days", "requirements")

class HistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = RequestHistory
        fields = ("previous", "status", "remarks", "created_at")

class AttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = RequestAttachment
        fields = ("id", "requirement", "original_name", "created_at")

class VerificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = RequestVerification
        fields = ("requirement", "name", "instructions", "mandatory", "verified", "reviewed_at")

class ReleaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReleaseRecord
        fields = ("recipient", "method", "released_at")

class RequestSerializer(serializers.ModelSerializer):
    document_name = serializers.CharField(source="document.name")
    status_label = serializers.CharField(source="get_status_display")
    student_name = serializers.CharField(source="student.get_full_name")
    attachments = AttachmentSerializer(many=True)
    verifications = VerificationSerializer(many=True)
    release = ReleaseSerializer(allow_null=True)

    class Meta:
        model = DocumentRequest
        fields = ("id", "number", "document", "document_name", "student_name", "copies", "purpose",
                  "remarks", "status", "status_label", "submitted_at", "release_instructions", "rejection_reason",
                  "attachments", "verifications", "release", "assigned_to")

class SubmitInput(serializers.Serializer):
    document = serializers.IntegerField(min_value=1)
    copies = serializers.IntegerField(min_value=1, max_value=30)
    purpose = serializers.CharField(max_length=500)
    remarks = serializers.CharField(required=False, allow_blank=True, max_length=4000)

class Remarks(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True, max_length=4000)
    internal_remarks = serializers.CharField(required=False, allow_blank=True, max_length=4000)

class AssignInput(Remarks):
    personnel = serializers.IntegerField(min_value=1)

class VerifyInput(Remarks):
    requirement = serializers.IntegerField(min_value=1)
    verified = serializers.BooleanField()

class RejectInput(Remarks):
    reason = serializers.CharField(max_length=4000)

class ReadyInput(Remarks):
    instructions = serializers.CharField(max_length=4000)

class ReleaseInput(Remarks):
    recipient = serializers.CharField(max_length=150)
    method = serializers.ChoiceField(choices=ReleaseRecord.Method.choices)
    release_remarks = serializers.CharField(required=False, allow_blank=True, max_length=4000)
    released_at = serializers.DateTimeField(required=False)

ACTION_INPUTS = {"assign": AssignInput, "verify": VerifyInput, "reject": RejectInput,
                 "ready": ReadyInput, "release": ReleaseInput, "approve": Remarks, "start-verification": Remarks}
