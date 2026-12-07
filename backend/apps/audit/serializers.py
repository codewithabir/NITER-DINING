from rest_framework import serializers

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.full_name", read_only=True, default="System")
    actor_role = serializers.CharField(source="actor.role", read_only=True, default="")

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "actor",
            "actor_name",
            "actor_role",
            "action",
            "target_table",
            "target_id",
            "previous_values",
            "new_values",
            "ip_address",
            "created_at",
        )
