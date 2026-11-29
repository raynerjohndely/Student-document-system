from statistics import mean

from django.db.models import Count, Prefetch
from django.db.models.functions import TruncMonth
from rest_framework import serializers

from accounts.models import User
from requests_management.models import FINAL, DocumentRequest, RequestHistory, Status

class ReportFilters(serializers.Serializer):
    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)
    document = serializers.IntegerField(required=False, min_value=1)
    personnel = serializers.IntegerField(required=False, min_value=1)
    status = serializers.ChoiceField(choices=Status.choices, required=False)

    def validate(self, attrs):
        if "start" in attrs and "end" in attrs and attrs["start"] > attrs["end"]:
            raise serializers.ValidationError("Start date must precede end date.")
        return attrs

def cohort(items, filters):
    fields = {"start": "submitted_at__date__gte", "end": "submitted_at__date__lte",
              "document": "document_id", "personnel": "assigned_to_id", "status": "status"}
    return items.filter(**{fields[key]: value for key, value in filters.items()})

def averages(items):
    processing, turnaround = [], []
    items = items.select_related("release").prefetch_related(Prefetch(
        "history", queryset=RequestHistory.objects.filter(status__in=[Status.PROCESSING, Status.READY]),
        to_attr="processing_events"))
    for item in items.iterator(chunk_size=200):
        times = {entry.status: entry.created_at for entry in item.processing_events}
        if Status.PROCESSING in times and Status.READY in times:
            processing.append((times[Status.READY] - times[Status.PROCESSING]).total_seconds() / 3600)
        if hasattr(item, "release"):
            turnaround.append((item.release.released_at - item.submitted_at).total_seconds() / 3600)
    return {"average_processing_hours": round(mean(processing), 2) if processing else None,
            "average_turnaround_hours": round(mean(turnaround), 2) if turnaround else None}

def summarize(items):
    counts = dict(items.order_by().values("status").annotate(total=Count("pk")).values_list("status", "total"))
    total = sum(counts.values())
    released = counts.get(Status.RELEASED, 0)
    return {
        "total_requests": total,
        "statuses": {key: counts.get(key, 0) for key, _ in Status.choices},
        "completion_rate": round(released / total * 100, 2) if total else 0,
        "pending": total - sum(counts.get(key, 0) for key in FINAL),
        **averages(items),
    }

def group(items, field):
    return list(items.order_by().values(field).annotate(total=Count("pk")).order_by(field).values_list(field, "total"))

def staff_performance(items):
    result = []
    for staff in User.objects.filter(role=User.Role.STAFF).order_by("username"):
        overall = summarize(items.filter(assigned_to=staff))
        released = items.filter(release__personnel=staff).count()
        result.append({"staff": staff.username, "recorded_releases": released, **overall})
    return result

def dashboard(items):
    monthly = items.order_by().annotate(month=TruncMonth("submitted_at")).values("month").annotate(total=Count("pk")).order_by("month")
    return {
        **summarize(items),
        "total_students": User.objects.filter(role=User.Role.STUDENT).count(),
        "documents": group(items, "document__name"),
        "monthly": [(row["month"].strftime("%Y-%m"), row["total"]) for row in monthly],
        "workload": group(items.exclude(status__in=FINAL).exclude(assigned_to=None), "assigned_to__username"),
    }
