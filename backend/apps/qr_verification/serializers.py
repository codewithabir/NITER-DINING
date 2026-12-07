from rest_framework import serializers

from .models import MealVerificationLog


class VerifyQRSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=256)


class MealVerificationLogSerializer(serializers.ModelSerializer):
    scanned_by_name = serializers.CharField(source="scanned_by.full_name", read_only=True)
    student_id = serializers.SerializerMethodField()
    student_name = serializers.SerializerMethodField()
    meal_type = serializers.SerializerMethodField()
    meal_date = serializers.SerializerMethodField()

    class Meta:
        model = MealVerificationLog
        fields = (
            "id",
            "outcome",
            "failure_reason",
            "submitted_token_prefix",
            "scanned_by",
            "scanned_by_name",
            "student_id",
            "student_name",
            "meal_type",
            "meal_date",
            "attempted_at",
        )

    def get_student_id(self, obj):
        if obj.meal_record:
            return obj.meal_record.student.student_id
        if obj.meal_token:
            return obj.meal_token.meal_request.student.student_id
        return None

    def get_student_name(self, obj):
        if obj.meal_record:
            return obj.meal_record.student.user.full_name
        if obj.meal_token:
            return obj.meal_token.meal_request.student.user.full_name
        return None

    def get_meal_type(self, obj):
        if obj.meal_record:
            return obj.meal_record.meal_type.name
        if obj.meal_token:
            return obj.meal_token.meal_request.meal_type.name
        return None

    def get_meal_date(self, obj):
        if obj.meal_record:
            return str(obj.meal_record.meal_date)
        if obj.meal_token:
            return str(obj.meal_token.meal_request.meal_date)
        return None
