from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Batch, Student, User


class BatchSerializer(serializers.ModelSerializer):
    student_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Batch
        fields = ["id", "name", "year", "is_active", "student_count", "created_at"]


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "full_name", "email", "phone", "role", "is_active"]
        read_only_fields = ["id", "username", "role"]


class StudentSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.CharField(source="user.email", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    batch_name = serializers.CharField(source="batch.name", read_only=True)
    batch = BatchSerializer(read_only=True)

    class Meta:
        model = Student
        fields = [
            "id", "student_id", "full_name", "username", "email", "phone", "batch", "batch_name",
            "department", "session", "dining_active", "created_at",
        ]


class StudentWriteSerializer(serializers.Serializer):
    """Create a Student together with the linked auth user (username = student_id)."""

    student_id = serializers.CharField(max_length=30)
    full_name = serializers.CharField(max_length=150)
    batch = serializers.PrimaryKeyRelatedField(queryset=Batch.objects.all())
    department = serializers.CharField(max_length=100, default="Textile Engineering", required=False)
    session = serializers.CharField(max_length=50, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)
    dining_active = serializers.BooleanField(default=True)

    def validate_student_id(self, value):
        value = value.strip()
        if Student.objects.filter(student_id=value).exists() or User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A student with this ID already exists.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        student_id = validated_data["student_id"]
        first, _, last = validated_data["full_name"].partition(" ")
        user = User.objects.create_user(
            username=student_id,
            password=validated_data["password"],
            first_name=first,
            last_name=last,
            email=validated_data.get("email", ""),
            phone=validated_data.get("phone", ""),
            role=User.Role.STUDENT,
        )
        return Student.objects.create(
            user=user,
            student_id=student_id,
            batch=validated_data["batch"],
            department=validated_data.get("department", "Textile Engineering"),
            session=validated_data.get("session", ""),
            dining_active=validated_data.get("dining_active", True),
        )


class StudentUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, required=False)
    batch = serializers.PrimaryKeyRelatedField(queryset=Batch.objects.all(), required=False)
    department = serializers.CharField(max_length=100, required=False)
    session = serializers.CharField(max_length=50, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    dining_active = serializers.BooleanField(required=False)

    @transaction.atomic
    def update(self, instance, validated_data):
        user = instance.user
        if "full_name" in validated_data:
            first, _, last = validated_data["full_name"].partition(" ")
            user.first_name, user.last_name = first, last
        for field in ("email", "phone"):
            if field in validated_data:
                setattr(user, field, validated_data[field])
        user.save()
        for field in ("batch", "department", "session", "dining_active"):
            if field in validated_data:
                setattr(instance, field, validated_data[field])
        instance.save()
        return instance


class StaffSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "full_name", "email", "phone", "role", "is_active", "password"]
        read_only_fields = ["id"]

    def validate_role(self, value):
        if value == User.Role.STUDENT:
            raise serializers.ValidationError("Use student management to create students.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)
            instance.save(update_fields=["password"])
        return instance


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["full_name"] = user.full_name
        if user.role == User.Role.STUDENT and hasattr(user, "student_profile"):
            token["student_id"] = user.student_profile.student_id
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user
        request = self.context.get("request")
        if request and request.data.get("admin_only") and not user.is_staff_role:
            raise serializers.ValidationError({"detail": "Admin or staff credentials are required."})
        profile = getattr(user, "student_profile", None)
        data["user"] = {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "phone": user.phone,
            "email": user.email,
            "student_id": profile.student_id if profile else None,
            "batch": profile.batch.name if profile else None,
            "dining_active": profile.dining_active if profile else None,
            "student": StudentSerializer(profile).data if profile else None,
            "needs_onboarding": user.role == User.Role.STUDENT and profile is None,
        }
        return data


class ProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    student = serializers.SerializerMethodField()
    needs_onboarding = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "first_name", "last_name", "full_name",
            "email", "phone", "role", "student", "needs_onboarding",
        ]

    def get_student(self, obj):
        profile = getattr(obj, "student_profile", None)
        return StudentSerializer(profile).data if profile else None

    def get_needs_onboarding(self, obj):
        return obj.role == User.Role.STUDENT and not hasattr(obj, "student_profile")


class StudentOnboardingSerializer(serializers.Serializer):
    """Complete a Google-authenticated student's profile with Student ID and Batch."""

    student_id = serializers.CharField(max_length=30)
    batch = serializers.PrimaryKeyRelatedField(queryset=Batch.objects.filter(is_active=True))
    full_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    department = serializers.CharField(max_length=100, default="Textile Engineering", required=False)
    session = serializers.CharField(max_length=50, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)

    def validate_student_id(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Student ID is required.")
        if Student.objects.filter(student_id__iexact=value).exists():
            raise serializers.ValidationError("A student with this Student ID already exists.")
        return value

    @transaction.atomic
    def save(self, user):
        full_name = self.validated_data.get("full_name", "").strip()
        if full_name:
            first, _, last = full_name.partition(" ")
            user.first_name = first
            user.last_name = last
        phone = self.validated_data.get("phone", "").strip()
        if phone:
            user.phone = phone
        user.save()

        return Student.objects.create(
            user=user,
            student_id=self.validated_data["student_id"],
            batch=self.validated_data["batch"],
            department=self.validated_data.get("department") or "Textile Engineering",
            session=self.validated_data.get("session", "").strip(),
            dining_active=True,
        )
