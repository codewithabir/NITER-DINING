from django.db import transaction
from django.db.models import Count, Q
from rest_framework import serializers

from apps.accounts.models import User

from .models import Batch, Student


class BatchSerializer(serializers.ModelSerializer):
    student_count = serializers.IntegerField(read_only=True)
    active_student_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Batch
        fields = (
            "id",
            "name",
            "code",
            "department",
            "intake_year",
            "is_active",
            "student_count",
            "active_student_count",
            "created_at",
        )
        read_only_fields = ("id", "created_at")


class StudentListSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    user_active = serializers.BooleanField(source="user.is_active", read_only=True)
    batch_name = serializers.CharField(source="batch.name", read_only=True)
    batch_code = serializers.CharField(source="batch.code", read_only=True)
    balance = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = (
            "id",
            "student_id",
            "full_name",
            "username",
            "email",
            "phone",
            "batch",
            "batch_name",
            "batch_code",
            "room_number",
            "hall_name",
            "guardian_phone",
            "dining_active",
            "user_active",
            "joined_date",
            "balance",
            "created_at",
        )

    def get_balance(self, obj):
        from apps.finance.services import get_student_balance

        return str(get_student_balance(obj))


class StudentCreateUpdateSerializer(serializers.Serializer):
    """Creates or updates both the linked User(role=STUDENT) and Student profile atomically."""

    student_id = serializers.CharField(max_length=40)
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    username = serializers.CharField(max_length=150, required=False)
    password = serializers.CharField(write_only=True, required=False, min_length=8)
    phone = serializers.CharField(max_length=25, required=False, allow_blank=True, default="")
    batch = serializers.PrimaryKeyRelatedField(queryset=Batch.objects.all())
    room_number = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    hall_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="NITER Main Hall")
    guardian_phone = serializers.CharField(max_length=25, required=False, allow_blank=True, default="")
    dining_active = serializers.BooleanField(required=False, default=True)
    joined_date = serializers.DateField(required=False)

    def validate_student_id(self, value):
        value = value.strip()
        qs = Student.objects.filter(student_id__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A student with this Student ID already exists.")
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        qs = User.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.user_id)
        if qs.exists():
            raise serializers.ValidationError("This email address is already in use.")
        return value

    def validate(self, attrs):
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError({"password": "Initial password is required."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        student_id = validated_data["student_id"]
        username = (validated_data.get("username") or student_id).strip()
        if User.objects.filter(username__iexact=username).exists():
            raise serializers.ValidationError({"username": "Username already exists."})

        user = User.objects.create_user(
            username=username,
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data["full_name"],
            phone=validated_data.get("phone", ""),
            role=User.Role.STUDENT,
        )
        student_kwargs = {
            "user": user,
            "batch": validated_data["batch"],
            "student_id": student_id,
            "room_number": validated_data.get("room_number", ""),
            "hall_name": validated_data.get("hall_name", "NITER Main Hall"),
            "guardian_phone": validated_data.get("guardian_phone", ""),
            "dining_active": validated_data.get("dining_active", True),
        }
        if validated_data.get("joined_date"):
            student_kwargs["joined_date"] = validated_data["joined_date"]
        return Student.objects.create(**student_kwargs)

    @transaction.atomic
    def update(self, instance, validated_data):
        user = instance.user
        if "full_name" in validated_data:
            user.full_name = validated_data["full_name"]
        if "email" in validated_data:
            user.email = validated_data["email"]
        if "phone" in validated_data:
            user.phone = validated_data["phone"]
        if validated_data.get("password"):
            user.set_password(validated_data["password"])
        user.save()

        for field in (
            "student_id",
            "batch",
            "room_number",
            "hall_name",
            "guardian_phone",
            "dining_active",
            "joined_date",
        ):
            if field in validated_data:
                setattr(instance, field, validated_data[field])
        instance.save()
        return instance
