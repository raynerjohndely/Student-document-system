from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from accounts.models import StudentProfile, User
from documents.models import DocumentRequirement, DocumentType
from requests_management.models import ReleaseRecord

class UserCreate(UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "contact_number", "role", "is_active")

class UserEdit(forms.ModelForm):
    class Meta(UserCreate.Meta):
        fields = ("username", "first_name", "last_name", "email", "contact_number", "is_active")

class ProfileForm(UserEdit):
    class Meta(UserEdit.Meta):
        fields = ("first_name", "last_name", "email", "contact_number")

class StudentForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ("student_id", "program", "year_level")

class DocumentForm(forms.ModelForm):
    class Meta:
        model = DocumentType
        fields = "__all__"

class RequirementForm(forms.ModelForm):
    class Meta:
        model = DocumentRequirement
        fields = ("name", "instructions", "mandatory", "active")

class AssignmentForm(forms.Form):
    personnel = forms.ModelChoiceField(queryset=User.objects.filter(role=User.Role.STAFF, is_active=True))
    remarks = forms.CharField(required=False, max_length=4000)

class WorkflowForm(forms.Form):
    remarks = forms.CharField(label="Student-visible remarks", required=False, max_length=4000, widget=forms.Textarea(attrs={"rows": 2}))
    internal_remarks = forms.CharField(required=False, max_length=4000, widget=forms.Textarea(attrs={"rows": 2}))

class VerificationForm(forms.Form):
    requirement = forms.IntegerField(widget=forms.HiddenInput)
    verified = forms.TypedChoiceField(choices=(("true", "Verified"), ("false", "Deficient")), coerce=lambda value: value == "true")
    internal_remarks = forms.CharField(required=False, max_length=4000)

class RejectForm(WorkflowForm):
    reason = forms.CharField(max_length=4000)

class ReadyForm(WorkflowForm):
    instructions = forms.CharField(max_length=4000)

class ReleaseForm(WorkflowForm):
    recipient = forms.CharField(max_length=150)
    method = forms.ChoiceField(choices=ReleaseRecord.Method.choices)
    released_at = forms.DateTimeField(required=False, help_text="Leave blank to use the current time.",
                                      widget=forms.DateTimeInput(attrs={"type": "datetime-local"}))
    release_remarks = forms.CharField(required=False, max_length=4000)

WORKFLOW_FORMS = {"assign": AssignmentForm, "verify": VerificationForm, "reject": RejectForm,
                  "ready": ReadyForm, "release": ReleaseForm, "approve": WorkflowForm, "start-verification": WorkflowForm}
