from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Prefetch
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, OpenApiParameter, extend_schema_view
from rest_framework import filters, generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from accounts.models import User
from documents.models import DocumentRequirement, DocumentType
from . import services
from .models import DocumentRequest, RequestAttachment, Status
from .serializers import (
    ACTION_INPUTS, AssignInput, DocumentSerializer, HistorySerializer, ReadyInput, RejectInput,
    ReleaseInput, Remarks, RequestSerializer, RequirementSerializer, SubmitInput, VerifyInput,
)

def invoke(operation, *args):
    try:
        return operation(*args)
    except DjangoValidationError as error:
        raise ValidationError({"detail": error.messages}) from error

def download(attachment):
    try:
        stream = attachment.file.open("rb")
    except FileNotFoundError as error:
        raise Http404 from error
    response = FileResponse(stream, as_attachment=True, filename=attachment.original_name,
                            content_type="application/octet-stream")
    response["Cache-Control"] = "private, no-store"
    return response

class Catalog(viewsets.ReadOnlyModelViewSet):
    serializer_class = DocumentSerializer
    queryset = DocumentType.objects.filter(active=True, available=True).order_by("name").prefetch_related(
        Prefetch("requirements", queryset=DocumentRequirement.objects.filter(active=True), to_attr="active_requirements")
    )
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "code"]

    @extend_schema(responses=RequirementSerializer(many=True))
    @action(detail=True)
    def requirements(self, request, pk=None):
        return Response(RequirementSerializer(self.get_object().active_requirements, many=True).data)

@extend_schema_view(list=extend_schema(parameters=[OpenApiParameter("status", str, enum=Status.values)]))
class Requests(viewsets.ReadOnlyModelViewSet):
    queryset = DocumentRequest.objects.none()
    lookup_value_converter = "int"
    serializer_class = RequestSerializer
    parser_classes = [MultiPartParser, JSONParser, FormParser]
    filter_backends = [filters.SearchFilter]
    search_fields = ["number", "document__name"]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return self.queryset
        items = services.visible_requests(self.request.user)
        if self.action == "list" and self.request.query_params.get("status"):
            items = items.filter(status=self.request.query_params["status"])
        return items.prefetch_related("attachments", "verifications").select_related("release")

    @extend_schema(request=SubmitInput, responses={201: RequestSerializer},
                   description="For multipart uploads, repeat the file field requirement_<id> for each file.")
    def create(self, request):
        serializer = SubmitInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = invoke(services.submit, request.user, serializer.validated_data, request.FILES)
        return Response(self.get_serializer(item).data, status=status.HTTP_201_CREATED)

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True)
    def history(self, request, pk=None):
        return Response(HistorySerializer(self.get_object().history.all(), many=True).data)

    @extend_schema(request={"multipart/form-data": {
        "type": "object",
        "additionalProperties": {"type": "array", "items": {"type": "string", "format": "binary"}},
    }}, description="Repeat the multipart file field requirement_<id> for each file.",
        responses={201: RequestSerializer})
    @action(detail=True, methods=["post"])
    def attachments(self, request, pk=None):
        item = self.get_object()
        invoke(services.upload_more, request.user, item.pk, request.FILES)
        item.refresh_from_db()
        return Response(self.get_serializer(item).data, status=201)

    def workflow(self, request, operation):
        item = self.get_object()
        data = ACTION_INPUTS[operation](data=request.data)
        data.is_valid(raise_exception=True)
        modified = invoke(services.act, request.user, item.pk, operation, data.validated_data)
        return Response(self.get_serializer(modified).data)

    @extend_schema(request=AssignInput)
    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        return self.workflow(request, "assign")

    @extend_schema(request=Remarks)
    @action(detail=True, methods=["post"], url_path="start-verification")
    def start_verification(self, request, pk=None):
        return self.workflow(request, "start-verification")

    @extend_schema(request=VerifyInput)
    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        return self.workflow(request, "verify")

    @extend_schema(request=Remarks)
    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self.workflow(request, "approve")

    @extend_schema(request=RejectInput)
    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self.workflow(request, "reject")

    @extend_schema(request=ReadyInput)
    @action(detail=True, methods=["post"])
    def ready(self, request, pk=None):
        return self.workflow(request, "ready")

    @extend_schema(request=ReleaseInput)
    @action(detail=True, methods=["post"])
    def release(self, request, pk=None):
        return self.workflow(request, "release")

class Assigned(Requests):
    def list(self, request, *args, **kwargs):
        if request.user.role != User.Role.STAFF:
            raise PermissionDenied()
        return super().list(request, *args, **kwargs)

class AttachmentDownload(generics.GenericAPIView):
    @extend_schema(responses={(200, "application/octet-stream"): bytes})
    def get(self, request, pk):
        item = get_object_or_404(RequestAttachment, pk=pk, request__in=services.visible_requests(request.user))
        return download(item)
