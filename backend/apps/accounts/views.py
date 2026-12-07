"""
Authentication & RBAC Account Management API views.
"""
from django.conf import settings
from django.db import transaction
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from rest_framework import generics, status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.core.permissions import IsSuperAdmin
from apps.core.throttling import LoginRateThrottle
from apps.students.models import Batch, Student

from .models import User
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    StaffUserManageSerializer,
    UserProfileSerializer,
)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            return Response(
                {"detail": "Invalid or already blacklisted token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)


class ProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        return Response({"detail": "Password updated successfully."})


class StaffUserViewSet(viewsets.ModelViewSet):
    """Super Admin endpoint to manage admin/manager/accountant/meal-manager users."""

    permission_classes = [IsSuperAdmin]
    serializer_class = StaffUserManageSerializer
    search_fields = ("username", "email", "full_name", "phone")
    filterset_fields = ("role", "is_active")

    def get_queryset(self):
        return User.objects.exclude(role=User.Role.STUDENT).order_by("-created_at")

    def destroy(self, request, *args, **kwargs):
        # Never hard-delete staff accounts to preserve audit/financial history
        instance = self.get_object()
        if instance.pk == request.user.pk:
            return Response(
                {"detail": "You cannot deactivate your own Super Admin account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.is_active = False
        instance.save(update_fields=["is_active"])
        return Response(
            {"detail": "Staff account deactivated."}, status=status.HTTP_200_OK
        )


def _issue_jwt_for_user(user: User) -> dict:
    refresh = RefreshToken.for_user(user)
    refresh["role"] = user.role
    refresh["full_name"] = user.full_name
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": UserProfileSerializer(user).data,
    }


def _verify_google_credential(credential: str) -> dict:
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "") or None
    idinfo = google_id_token.verify_oauth2_token(
        credential,
        google_requests.Request(),
        client_id,
    )
    if not idinfo.get("email") or not idinfo.get("email_verified"):
        raise ValueError("Google account email is not verified.")
    return idinfo


class GoogleAuthView(APIView):
    """
    Verify Google ID token:
    - Existing user -> log in immediately and return JWT tokens.
    - New user -> return needs_onboarding=True with verified email & name.
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        credential = request.data.get("credential", "").strip()
        if not credential:
            return Response(
                {"detail": "Google credential token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            idinfo = _verify_google_credential(credential)
        except Exception as exc:
            return Response(
                {"detail": f"Invalid Google token: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = idinfo["email"].strip().lower()
        user = User.objects.filter(email__iexact=email).first()
        if user:
            if not user.is_active:
                return Response(
                    {"detail": "This account is deactivated. Contact NITER DINING administration."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            return Response(_issue_jwt_for_user(user), status=status.HTTP_200_OK)

        return Response(
            {
                "needs_onboarding": True,
                "email": email,
                "full_name": idinfo.get("name", ""),
            },
            status=status.HTTP_200_OK,
        )


class GoogleCompleteSignupView(APIView):
    """
    Complete student registration after Google Sign-Up by providing Student ID & Batch.
    Re-verifies the Google credential so email cannot be spoofed.
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    @transaction.atomic
    def post(self, request):
        credential = request.data.get("credential", "").strip()
        student_id = request.data.get("student_id", "").strip()
        batch_id = request.data.get("batch")
        room_number = request.data.get("room_number", "").strip()
        phone = request.data.get("phone", "").strip()

        if not credential or not student_id or not batch_id:
            return Response(
                {"detail": "Google credential, Student ID, and Batch are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            idinfo = _verify_google_credential(credential)
        except Exception as exc:
            return Response(
                {"detail": f"Invalid Google token: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = idinfo["email"].strip().lower()
        full_name = (request.data.get("full_name") or idinfo.get("name") or student_id).strip()

        if User.objects.filter(email__iexact=email).exists():
            return Response(
                {"detail": "An account with this email already exists. Please Sign In."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if Student.objects.filter(student_id__iexact=student_id).exists():
            return Response(
                {"detail": "A student with this Student ID is already registered."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        batch = Batch.objects.filter(pk=batch_id, is_active=True).first()
        if not batch:
            return Response(
                {"detail": "Selected batch is invalid or inactive."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User(
            username=student_id,
            email=email,
            full_name=full_name,
            phone=phone,
            role=User.Role.STUDENT,
        )
        user.set_unusable_password()
        user.save()

        Student.objects.create(
            user=user,
            batch=batch,
            student_id=student_id,
            room_number=room_number,
            hall_name="NITER Main Hall",
            dining_active=True,
        )

        return Response(_issue_jwt_for_user(user), status=status.HTTP_201_CREATED)


class PublicBatchListView(APIView):
    """Public list of active batches for the student Google Sign-Up form."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        batches = Batch.objects.filter(is_active=True).values("id", "name", "code", "intake_year")
        return Response(list(batches))
