from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import (
    Announcement,
    MealRecord,
    MealRequest,
    MealType,
    MealToken,
    MealVerificationLog,
    Menu,
    MenuItem,
)


class MealTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MealType
        fields = ["id", "code", "name", "service_start", "service_end"]


class MenuItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItem
        fields = ["id", "name", "description", "position"]


class MenuSerializer(serializers.ModelSerializer):
    meal_type = MealTypeSerializer(read_only=True)
    items = MenuItemSerializer(many=True, read_only=True)

    class Meta:
        model = Menu
        fields = ["id", "date", "meal_type", "description", "is_published", "items", "created_at", "updated_at"]


class MenuWriteSerializer(serializers.ModelSerializer):
    meal_type_id = serializers.PrimaryKeyRelatedField(
        source="meal_type", queryset=MealType.objects.filter(is_active=True), write_only=True
    )
    items = MenuItemSerializer(many=True, required=False)

    class Meta:
        model = Menu
        fields = ["id", "date", "meal_type_id", "description", "is_published", "items"]

    def validate(self, attrs):
        date = attrs.get("date", getattr(self.instance, "date", None))
        meal_type = attrs.get("meal_type", getattr(self.instance, "meal_type", None))
        qs = Menu.objects.filter(date=date, meal_type=meal_type)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A menu already exists for this date and meal type.")
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop("items", [])
        menu = Menu.objects.create(**validated_data)
        for i, item in enumerate(items):
            MenuItem.objects.create(menu=menu, position=item.get("position", i), **{
                k: v for k, v in item.items() if k != "id"
            })
        return menu

    @transaction.atomic
    def update(self, instance, validated_data):
        items = validated_data.pop("items", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if items is not None:
            instance.items.all().delete()
            for i, item in enumerate(items):
                MenuItem.objects.create(menu=instance, position=item.get("position", i), **{
                    k: v for k, v in item.items() if k != "id"
                })
        return instance


class AnnouncementSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default="")

    class Meta:
        model = Announcement
        fields = ["id", "title", "body", "is_active", "published_at", "created_by_name"]


class MealTokenStatusSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()

    class Meta:
        model = MealToken
        fields = ["status", "expires_at", "used_at", "issued_at"]

    def get_status(self, obj):
        if obj.used_at:
            return "used"
        if obj.revoked_at:
            return "revoked"
        if obj.expires_at <= timezone.now():
            return "expired"
        return "active"


class MealRequestSerializer(serializers.ModelSerializer):
    student_id = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    batch = serializers.CharField(source="student.batch.name", read_only=True)
    meal_type_name = serializers.CharField(source="meal_type.name", read_only=True)
    meal_type_code = serializers.CharField(source="meal_type.code", read_only=True)
    token_status = serializers.SerializerMethodField()
    can_cancel = serializers.BooleanField(read_only=True)
    has_meal_record = serializers.SerializerMethodField()

    class Meta:
        model = MealRequest
        fields = [
            "id", "student_id", "student_name", "batch", "meal_date", "meal_type", "meal_type_name",
            "meal_type_code", "status", "requested_at", "reviewed_at", "review_note", "token_status",
            "can_cancel", "has_meal_record",
        ]

    def get_token_status(self, obj):
        token = getattr(obj, "token", None)
        if not token:
            return "none"
        return MealTokenStatusSerializer(token).data["status"]

    def get_has_meal_record(self, obj):
        return hasattr(obj, "meal_record")


class MealRequestCreateSerializer(serializers.Serializer):
    meal_date = serializers.DateField()
    meal_type = serializers.SlugRelatedField(slug_field="code", queryset=MealType.objects.filter(is_active=True))


class MealRecordSerializer(serializers.ModelSerializer):
    meal_type_name = serializers.CharField(source="meal_type.name", read_only=True)
    meal_type_code = serializers.CharField(source="meal_type.code", read_only=True)
    verified_by_name = serializers.CharField(source="verified_by.full_name", read_only=True, default="")
    student_id = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)

    class Meta:
        model = MealRecord
        fields = [
            "id", "student_id", "student_name", "meal_date", "meal_type_name", "meal_type_code", "method",
            "verified_at", "verified_by_name", "note",
        ]


class VerificationLogSerializer(serializers.ModelSerializer):
    student_id = serializers.CharField(source="student.student_id", read_only=True, default=None)
    scanned_by_name = serializers.CharField(source="scanned_by.full_name", read_only=True, default="")

    class Meta:
        model = MealVerificationLog
        fields = ["id", "student_id", "result", "message", "scanned_by_name", "created_at"]


class VerifyQrSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=512)


class ManualMealEntrySerializer(serializers.Serializer):
    student_id = serializers.CharField()
    meal_date = serializers.DateField()
    meal_type = serializers.SlugRelatedField(slug_field="code", queryset=MealType.objects.filter(is_active=True))
    reason = serializers.CharField(min_length=5, max_length=255)


class ReviewSerializer(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, max_length=255)


class StudentLookupSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    student_id = serializers.CharField()
    full_name = serializers.CharField()
    batch = serializers.CharField()
    dining_active = serializers.BooleanField()
    balance = serializers.CharField()
    today_meals = serializers.DictField()
