from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminStaff

from .models import AuditLog


class AuditLogListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != "super_admin":
            return Response({"detail": "Only super admins can view audit logs."}, status=403)
        qs = AuditLog.objects.select_related("user").all()[:500]
        data = [
            {
                "id": log.id,
                "created_at": log.created_at,
                "user": log.user.full_name if log.user else None,
                "action": log.action,
                "model_name": log.model_name,
                "object_id": log.object_id,
                "old_values": log.old_values,
                "new_values": log.new_values,
                "ip_address": log.ip_address,
            }
            for log in qs
        ]
        return Response({"count": len(data), "results": data})
