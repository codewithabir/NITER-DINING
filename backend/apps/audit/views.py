from rest_framework import viewsets

from apps.core.permissions import allow_roles

from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only, tamper-evident audit log viewer for authorized staff."""

    serializer_class = AuditLogSerializer
    permission_classes = [allow_roles("SUPER_ADMIN", "DINING_MANAGER", "ACCOUNTANT")]
    search_fields = ("action", "target_table", "target_id", "actor__full_name", "actor__username")
    filterset_fields = ("action", "target_table")

    def get_queryset(self):
        qs = AuditLog.objects.select_related("actor").all()
        role = self.request.user.role
        if role == "ACCOUNTANT":
            qs = qs.filter(
                target_table__in=(
                    "deposits",
                    "expenses",
                    "student_transactions",
                    "monthly_financial_summaries",
                )
            )
        return qs
