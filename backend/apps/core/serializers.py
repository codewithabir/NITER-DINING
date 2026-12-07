from rest_framework import serializers

from .models import Announcement, DiningSettings


class DiningSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiningSettings
        fields = (
            "id",
            "lunch_request_deadline_hours",
            "dinner_request_deadline_hours",
            "cancellation_deadline_hours",
            "max_advance_request_days",
            "qr_grace_minutes_before",
            "qr_grace_minutes_after",
            "auto_approve_requests",
            "updated_at",
        )
        read_only_fields = ("id", "updated_at")


class AnnouncementSerializer(serializers.ModelSerializer):
    posted_by_name = serializers.CharField(
        source="posted_by.full_name", read_only=True
    )

    class Meta:
        model = Announcement
        fields = (
            "id",
            "title",
            "body",
            "priority",
            "is_active",
            "expires_at",
            "posted_by",
            "posted_by_name",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "posted_by", "posted_by_name", "created_at", "updated_at")
