from drf_spectacular.utils import extend_schema
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Notification

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "request", "title", "message", "read", "created_at")

class CountSerializer(serializers.Serializer):
    count = serializers.IntegerField()

class Notifications(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    queryset = Notification.objects.none()
    lookup_value_converter = 'int'

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return self.queryset
        return self.request.user.notifications.all()

    @extend_schema(responses=CountSerializer)
    @action(detail=False, url_path="unread-count")
    def unread_count(self, request):
        return Response({"count": self.get_queryset().filter(read=False).count()})

    @extend_schema(request=None)
    @action(detail=True, methods=["patch"])
    def read(self, request, pk=None):
        item = self.get_object()
        item.read = True
        item.save(update_fields=["read"])
        return Response(self.get_serializer(item).data)

    @extend_schema(request=None, responses=CountSerializer)
    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        return Response({"count": self.get_queryset().filter(read=False).update(read=True)})
