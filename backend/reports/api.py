from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from accounts.models import User
from requests_management.models import DocumentRequest
from requests_management.serializers import RequestSerializer
from .services import ReportFilters, averages, cohort, dashboard, staff_performance

class IsAdministrator(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.ADMIN

class Filtered:
    permission_classes = [IsAdministrator]

    def get_queryset(self):
        filters = ReportFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return cohort(DocumentRequest.objects.select_related("document", "student", "assigned_to"), filters.validated_data)

class RequestReport(Filtered, generics.ListAPIView):
    serializer_class = RequestSerializer

    @extend_schema(parameters=[ReportFilters])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

class Report(Filtered, generics.GenericAPIView):
    calculate = staticmethod(dashboard)
    serializer_class = serializers.DictField

    @extend_schema(parameters=[ReportFilters], responses={200: dict})
    def get(self, request):
        return Response(self.calculate(self.get_queryset()))

class ProcessingTime(Report):
    calculate = staticmethod(averages)

class StaffPerformance(Report):
    calculate = staticmethod(staff_performance)
