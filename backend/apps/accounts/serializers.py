"""
Serializers for authentication, profile management, and staff account management.
"""
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User


class UserProfileSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    student_profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "full_name",
            "phone",
            "role",
            "role_display",
            "is_active",
            "created_at",
            "student_profile",
        )
        read_only_fields = ("id", "username", "role", "is_active", "created_at")

    def get_student_profile(self, obj):
        # Safely attach student info once the students app is connected in Phase 2
        profile = getattr(obj, "student_profile", None)
        if profile is None:
            return None
        return {
            "id": profile.id,
            "student_id": profile.student_id,
            "batch_id": profile.batch_id,
            "batch_name": profile.batch.name if profile.batch_id else None,
            "room_number": profile.room_number,
            "hall_name": profile.hall_name,
            "dining_active": profile.dining_active,
        }


class LoginSerializer(serializers.Serializer):
    """Allow login by username or email."""

    identifier = serializers.CharField(
        help_text="Username or email address",
    )
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs):
        identifier = attrs.get("identifier", "").strip()
        password = attrs.get("password", "")

        user = authenticate(
            request=self.context.get("request"),
            username=identifier,
            password=password,
        )

        # Fallback: lookup by email (case-insensitive)
        if user is None and "@" in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user:
                user = authenticate(
                    request=self.context.get("request"),
                    username=matched_user.username,
                    password=password,
                )

        if user is None:
            raise serializers.ValidationError("Invalid credentials. Please try again.")
        if not user.is_active:
            raise serializers.ValidationError(
                "This account is deactivated. Contact NITER DINING administration."
            )

        refresh = RefreshToken.for_user(user)
        refresh["role"] = user.role
        refresh["full_name"] = user.full_name

        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": UserProfileSerializer(user).data,
        }


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        validate_password(value, self.context["request"].user)
        return value


class StaffUserManageSerializer(serializers.ModelSerializer):
    """Used by Super Admin to create/update administrative & manager accounts."""

    password = serializers.CharField(write_only=True, required=False, min_length=8)
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "full_name",
            "phone",
            "role",
            "role_display",
            "is_active",
            "password",
            "created_at",
        )
        read_only_fields = ("id", "created_at")

    def validate_role(self, value):
        if value == User.Role.STUDENT:
            raise serializers.ValidationError(
                "Create student accounts via the Student Management module."
            )
        return value

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        if not password:
            raise serializers.ValidationError({"password": "Password is required."})
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        if password:
            instance.set_password(password)
        instance.save()
        return instance
