from django.db import connection
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from apps.core.permissions import IsDiningManager, IsSuperAdmin

from .models import Announcement, DiningSettings
from .serializers import AnnouncementSerializer, DiningSettingsSerializer


class HealthCheckView(APIView):
    """Lightweight health check for monitoring & frontend connectivity checks."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            db_ok = False
        return Response(
            {
                "status": "ok" if db_ok else "degraded",
                "service": "NITER DINING API",
                "database": "connected" if db_ok else "unreachable",
            }
        )


class DiningSettingsView(generics.RetrieveUpdateAPIView):
    """Super Admin can view and update global dining rules & deadlines."""

    serializer_class = DiningSettingsSerializer
    permission_classes = [IsSuperAdmin]

    def get_object(self):
        return DiningSettings.get_solo()

    def perform_update(self, serializer):
        before = DiningSettingsSerializer(self.get_object()).data
        instance = serializer.save()
        after = DiningSettingsSerializer(instance).data
        log_audit_event(
            actor=self.request.user,
            action="UPDATE_DINING_SETTINGS",
            target_table="dining_settings",
            target_id=instance.pk,
            previous_values=before,
            new_values=after,
            request=self.request,
        )


class AnnouncementAdminViewSet(viewsets.ModelViewSet):
    """Super Admin and Dining Manager manage dining announcements."""

    queryset = Announcement.objects.select_related("posted_by").all()
    serializer_class = AnnouncementSerializer
    permission_classes = [IsDiningManager]
    search_fields = ("title", "body")
    filterset_fields = ("priority", "is_active")

    def perform_create(self, serializer):
        instance = serializer.save(posted_by=self.request.user)
        log_audit_event(
            actor=self.request.user,
            action="CREATE_ANNOUNCEMENT",
            target_table="announcements",
            target_id=instance.pk,
            new_values={"title": instance.title, "priority": instance.priority},
            request=self.request,
        )


class ActiveAnnouncementListView(generics.ListAPIView):
    """Authenticated users (including students) can read active, non-expired announcements."""

    serializer_class = AnnouncementSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        now = timezone.now()
        return (
            Announcement.objects.filter(is_active=True)
            .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))
            .select_related("posted_by")
            .order_by("-created_at")[:10]
        )
