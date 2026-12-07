from rest_framework import serializers

from apps.menus.models import MealType
from apps.qr_verification.models import MealToken

from .models import MealRecord, MealRequest


class MealRequestSerializer(serializers.ModelSerializer):
    student_code = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    batch_name = serializers.CharField(source="student.batch.name", read_only=True)
    meal_type_code = serializers.CharField(source="meal_type.code", read_only=True)
    meal_type_name = serializers.CharField(source="meal_type.name", read_only=True)
    reviewed_by_name = serializers.CharField(
        source="reviewed_by.full_name", read_only=True, default=None
    )
    token_status = serializers.SerializerMethodField()
    is_confirmed = serializers.SerializerMethodField()

    class Meta:
        model = MealRequest
        fields = (
            "id",
            "student",
            "student_code",
            "student_name",
            "batch_name",
            "meal_date",
            "meal_type",
            "meal_type_code",
            "meal_type_name",
            "status",
            "requested_at",
            "reviewed_by",
            "reviewed_by_name",
            "reviewed_at",
            "rejection_reason",
            "token_status",
            "is_confirmed",
        )
        read_only_fields = (
            "id",
            "student",
            "status",
            "requested_at",
            "reviewed_by",
            "reviewed_at",
            "rejection_reason",
        )

    def get_token_status(self, obj):
        latest = obj.tokens.order_by("-issued_at").first()
        return latest.status if latest else None

    def get_is_confirmed(self, obj):
        return hasattr(obj, "confirmed_record") and obj.confirmed_record is not None


class StudentCreateMealRequestSerializer(serializers.Serializer):
    meal_date = serializers.DateField()
    meal_type = serializers.PrimaryKeyRelatedField(
        queryset=MealType.objects.filter(is_active=True)
    )


class MealRecordSerializer(serializers.ModelSerializer):
    student_code = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    batch_name = serializers.CharField(source="student.batch.name", read_only=True)
    meal_type_code = serializers.CharField(source="meal_type.code", read_only=True)
    meal_type_name = serializers.CharField(source="meal_type.name", read_only=True)
    verified_by_name = serializers.CharField(source="verified_by.full_name", read_only=True)

    class Meta:
        model = MealRecord
        fields = (
            "id",
            "student",
            "student_code",
            "student_name",
            "batch_name",
            "meal_date",
            "meal_type",
            "meal_type_code",
            "meal_type_name",
            "verification_method",
            "verified_by",
            "verified_by_name",
            "verified_at",
            "manual_reason",
        )


class ManualMealEntrySerializer(serializers.Serializer):
    student_id = serializers.CharField(max_length=40)
    meal_date = serializers.DateField()
    meal_type = serializers.PrimaryKeyRelatedField(
        queryset=MealType.objects.filter(is_active=True)
    )
    reason = serializers.CharField(max_length=500)
