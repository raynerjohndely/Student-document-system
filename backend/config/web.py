import csv
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from documents.models import DocumentType
from reports import services as reporting
from requests_management import services
from requests_management.api import download
from requests_management.models import FINAL, AuditLog, ReleaseRecord, RequestAttachment, Status
from . import forms

def role_required(*roles):
    def decorate(view):
        @login_required
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied()
            return view(request, *args, **kwargs)
        return wrapped
    return decorate

office = role_required(User.Role.ADMIN, User.Role.STAFF)
admin = role_required(User.Role.ADMIN)

class Login(auth_views.LoginView):
    template_name = "login.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        apk = "downloads/student-records.apk"
        if finders.find(apk):
            context["android_apk"] = apk
        return context

    def post(self, request, *args, **kwargs):
        key = f"web-auth:{request.META.get('REMOTE_ADDR', '')}"
        cache.add(key, 0, 60)
        try:
            attempts = cache.incr(key)
        except ValueError:
            cache.add(key, 1, 60)
            attempts = 1
        if attempts > 12:
            return HttpResponse("Too many sign-in attempts. Try again in one minute.", status=429)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        if form.get_user().role == User.Role.STUDENT:
            form.add_error(None, "Students sign in using the mobile application.")
            return self.form_invalid(form)
        return super().form_valid(form)

def page(request, items):
    return Paginator(items, 20).get_page(request.GET.get("page"))

def table(request, title, columns, rows, *, result=None, create=None, status=False):
    query = request.GET.copy()
    query.pop("page", None)
    return render(request, "table.html", {"title": title, "columns": columns, "rows": rows,
        "page": result, "create": create, "query": query.urlencode(), "status_filter": status,
        "statuses": Status.choices})

@office
def dashboard(request):
    items = services.visible_requests(request.user)
    data = reporting.dashboard(items)
    cards = [("Requests", data["total_requests"])]
    if request.user.role == User.Role.ADMIN:
        cards.insert(0, ("Students", data["total_students"]))
    cards.extend((label, data["statuses"][key]) for key, label in Status.choices)
    cards.append(("Average turnaround (hours)", data["average_turnaround_hours"]))
    charts = [
        {"name": "Requests by document", "data": data["documents"], "type": "bar"},
        {"name": "Requests by status", "data": [(label, data["statuses"][key]) for key, label in Status.choices], "type": "doughnut"},
        {"name": "Monthly volume", "data": data["monthly"], "type": "line"},
        {"name": "Released and pending", "data": [("Released", data["statuses"][Status.RELEASED]), ("Pending", data["pending"])], "type": "doughnut"},
    ]
    if request.user.role == User.Role.ADMIN:
        charts.append({"name": "Staff workload", "data": data["workload"], "type": "bar"})
    return render(request, "dashboard.html", {"title": "Dashboard", "cards": cards, "charts": charts, "recent": items[:5]})

@office
def requests(request, queue="all"):
    items = services.visible_requests(request.user)
    queues = {"processing": [Status.PROCESSING], "ready": [Status.READY], "closed": FINAL}
    if queue in queues:
        items = items.filter(status__in=queues[queue])
    if request.GET.get("status") in Status.values:
        items = items.filter(status=request.GET["status"])
    term = request.GET.get("q", "").strip()
    if term:
        items = items.filter(Q(number__icontains=term) | Q(document__name__icontains=term) |
                             Q(student__username__icontains=term))
    result = page(request, items)
    rows = [(item, [item.number, item.document, item.student.get_full_name() or item.student.username,
                    item.get_status_display(), item.assigned_to or "Unassigned", item.submitted_at],
             f"/requests/{item.pk}/") for item in result]
    return table(request, {"processing": "Processing queue", "ready": "Ready for release", "closed": "Completed requests"}.get(
        queue, "All requests" if request.user.role == User.Role.ADMIN else "Assigned requests"),
        ["Request", "Document", "Student", "Status", "Personnel", "Submitted"], rows, result=result, status=True)

@office
def detail(request, pk):
    item = get_object_or_404(services.visible_requests(request.user), pk=pk)
    actions = []
    verification = []
    if request.user.role == User.Role.ADMIN and item.status not in FINAL:
        actions.append(("assign", "Assign personnel", forms.AssignmentForm(initial={"personnel": item.assigned_to})))
    if request.user.role == User.Role.STAFF:
        allowed = {
            Status.SUBMITTED: [("start-verification", "Start verification")],
            Status.VERIFYING: [("approve", "Approve for processing"), ("reject", "Reject request")],
            Status.PROCESSING: [("ready", "Mark ready for release")],
            Status.READY: [("release", "Record release")],
        }.get(item.status, [])
        actions.extend((key, label, forms.WORKFLOW_FORMS[key]()) for key, label in allowed)
        if item.status == Status.VERIFYING:
            verification = [(entry, forms.VerificationForm(initial={
                "requirement": entry.requirement_id, "internal_remarks": entry.remarks,
                "verified": "true" if entry.verified else "false"})) for entry in item.verifications.all()]
    return render(request, "detail.html", {"title": item.number, "item": item, "actions": actions, "verification": verification})

@office
@require_POST
def workflow(request, pk, action):
    get_object_or_404(services.visible_requests(request.user), pk=pk)
    if action not in forms.WORKFLOW_FORMS:
        raise PermissionDenied()
    form = forms.WORKFLOW_FORMS[action](request.POST)
    if form.is_valid():
        values = form.cleaned_data
        if action == "assign":
            values["personnel"] = values["personnel"].pk
        try:
            services.act(request.user, pk, action, values)
            messages.success(request, "Request updated.")
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
    else:
        messages.error(request, " ".join(f"{name}: {', '.join(errors)}" for name, errors in form.errors.items()))
    return redirect("request-detail", pk=pk)

@office
def attachment(request, pk):
    item = get_object_or_404(RequestAttachment, pk=pk, request__in=services.visible_requests(request.user))
    return download(item)

@admin
def users(request, role=None):
    items = User.objects.order_by("username")
    if role in User.Role.values:
        items = items.filter(role=role)
    term = request.GET.get("q", "")
    items = items.filter(Q(username__icontains=term) | Q(email__icontains=term))
    result = page(request, items)
    rows = [(None, [user.username, user.get_full_name(), user.email, user.get_role_display(),
                    "Active" if user.is_active else "Inactive"], f"/users/edit/{user.pk}/") for user in result]
    return table(request, {User.Role.STUDENT: "Student management", User.Role.STAFF: "Personnel management"}.get(role, "User management"),
                 ["Username", "Name", "Email", "Role", "Account"], rows, result=result, create="/users/new/")

@admin
def edit_user(request, pk=None):
    user = get_object_or_404(User, pk=pk) if pk else None
    if user and user.is_superuser and request.user.pk != user.pk:
        raise PermissionDenied()
    data = request.POST if request.method == "POST" else None
    form = (forms.UserEdit if user else forms.UserCreate)(data, instance=user)
    existing = getattr(user, "student_profile", None)
    show_student = (user and user.role == User.Role.STUDENT) or user is None
    student = forms.StudentForm(data, instance=existing, prefix="student")
    if request.method == "POST" and form.is_valid():
        candidate = form.save(commit=False)
        if candidate.pk == request.user.pk and not candidate.is_active:
            form.add_error("is_active", "You cannot deactivate your own account.")
        elif candidate.role != User.Role.STUDENT or student.is_valid():
            with transaction.atomic():
                candidate.save()
                if candidate.role == User.Role.STUDENT:
                    info = student.save(commit=False)
                    info.user = candidate
                    info.save()
                services.audit(request.user, "user_updated" if pk else "user_created", details=f"User {candidate.pk}")
            messages.success(request, "Account saved.")
            return redirect("users")
    return render(request, "form.html", {"title": "Edit account" if pk else "New account", "form": form,
                                         "extra_form": student if show_student else None})

@admin
def catalog(request):
    term = request.GET.get("q", "")
    items = DocumentType.objects.filter(Q(name__icontains=term) | Q(code__icontains=term)).order_by("name")
    result = page(request, items)
    rows = [(None, [doc.code, doc.name, doc.processing_days, "Active" if doc.active else "Inactive",
                    "Available" if doc.available else "Unavailable"], f"/catalog/{doc.pk}/") for doc in result]
    return table(request, "Document catalog", ["Code", "Document", "Days", "Status", "Availability"],
                 rows, result=result, create="/catalog/new/")

@admin
def edit_document(request, pk=None):
    document = get_object_or_404(DocumentType, pk=pk) if pk else None
    form = forms.DocumentForm(request.POST if request.method == "POST" else None, instance=document)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            record = form.save()
            services.audit(request.user, "document_saved", details=record.code)
        return redirect("document-edit", pk=record.pk)
    return render(request, "form.html", {"title": document.name if document else "New document", "form": form, "document": document})

@admin
def edit_requirement(request, document, pk=None):
    parent = get_object_or_404(DocumentType, pk=document)
    requirement = get_object_or_404(parent.requirements, pk=pk) if pk else None
    form = forms.RequirementForm(request.POST if request.method == "POST" else None, instance=requirement)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            DocumentType.objects.select_for_update().get(pk=parent.pk)
            record = form.save(commit=False)
            record.document = parent
            record.save()
            services.audit(request.user, "requirement_saved", details=f"{parent.code}: {record.name}")
        return redirect("document-edit", pk=parent.pk)
    return render(request, "form.html", {"title": "Document requirement", "form": form})

@admin
def releases(request):
    term = request.GET.get("q", "")
    items = ReleaseRecord.objects.select_related("request", "personnel").filter(
        Q(request__number__icontains=term) | Q(recipient__icontains=term)).order_by("-released_at")
    result = page(request, items)
    return table(request, "Release records", ["Request", "Recipient", "Method", "Personnel", "Date"],
                 [(None, [row.request.number, row.recipient, row.get_method_display(), row.personnel, row.released_at],
                   f"/requests/{row.request_id}/") for row in result], result=result)

@admin
def activity(request):
    items = AuditLog.objects.select_related("actor", "request").filter(action__icontains=request.GET.get("q", ""))
    result = page(request, items)
    return table(request, "Activity log", ["Action", "Actor", "Request", "Details", "Date"],
                 [(None, [row.action, row.actor, row.request or "", row.details, row.created_at],
                   f"/requests/{row.request_id}/" if row.request_id else None) for row in result], result=result)

@office
def notifications(request):
    return render(request, "notifications.html", {"title": "Notifications",
                  "page": page(request, request.user.notifications.all()),
                  "unread": request.user.notifications.filter(read=False).count()})

@office
@require_POST
def read_notification(request, pk=None):
    items = request.user.notifications.filter(read=False)
    if pk is not None:
        items = items.filter(pk=pk)
    items.update(read=True)
    return redirect("notifications")

@office
def profile(request):
    form = forms.ProfileForm(request.POST if request.method == "POST" else None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        services.audit(request.user, "profile_updated")
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "form.html", {"title": "Profile settings", "form": form})

def csv_value(value):
    return "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value

@admin
def reports(request):
    input_data = {key: value for key, value in request.GET.items() if value}
    period = input_data.get("period")
    today = timezone.localdate()
    if period in ("daily", "weekly", "monthly"):
        input_data["start"] = {"daily": today, "weekly": today - timedelta(days=today.weekday()),
                               "monthly": today.replace(day=1)}[period].isoformat()
        input_data["end"] = today.isoformat()
    filters = reporting.ReportFilters(data=input_data)
    valid = filters.is_valid()
    items = services.visible_requests(request.user)
    if valid:
        items = reporting.cohort(items, filters.validated_data)
    else:
        messages.error(request, str(filters.errors))
        items = items.none()
    if request.GET.get("export") == "csv" and valid:
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="request-report.csv"'
        writer = csv.writer(response)
        writer.writerow(["Request", "Document", "Status", "Personnel", "Submitted"])
        for item in items.iterator():
            writer.writerow(map(csv_value, [item.number, item.document.name, item.get_status_display(),
                                           str(item.assigned_to or ""), item.submitted_at.isoformat()]))
        return response
    query = request.GET.copy()
    query.pop("page", None)
    query.pop("export", None)
    data = {**reporting.summarize(items), "documents": reporting.group(items, "document__name")}
    return render(request, "reports.html", {"title": "Reports and analytics", "data": data,
        "staff": reporting.staff_performance(items), "page": page(request, items), "documents": DocumentType.objects.order_by("name"),
        "personnel": User.objects.filter(role=User.Role.STAFF).order_by("username"), "statuses": Status.choices,
        "query": query.urlencode()})

urlpatterns = [
    path("", dashboard, name="dashboard"),
    path("login/", Login.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("requests/", requests, name="requests"),
    path("requests/queue/<slug:queue>/", requests),
    path("requests/<int:pk>/", detail, name="request-detail"),
    path("requests/<int:pk>/<slug:action>/", workflow, name="workflow"),
    path("attachments/<int:pk>/download/", attachment, name="web-attachment"),
    path("users/", users, name="users"),
    path("users/new/", edit_user),
    path("users/edit/<int:pk>/", edit_user),
    path("users/<slug:role>/", users),
    path("catalog/", catalog),
    path("catalog/new/", edit_document),
    path("catalog/<int:pk>/", edit_document, name="document-edit"),
    path("catalog/<int:document>/requirements/new/", edit_requirement),
    path("catalog/<int:document>/requirements/<int:pk>/", edit_requirement),
    path("releases/", releases),
    path("activity/", activity),
    path("notifications/", notifications, name="notifications"),
    path("notifications/read/", read_notification),
    path("notifications/<int:pk>/read/", read_notification),
    path("profile/", profile, name="profile"),
    path("reports/", reports),
]
