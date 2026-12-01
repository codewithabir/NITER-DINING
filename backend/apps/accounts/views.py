import json
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.audit.services import log_action

from .models import Batch, Student, User
from .permissions import IsAdminStaff, IsManager, IsStudent
from .serializers import (
    BatchSerializer,
    LoginSerializer,
    ProfileSerializer,
    StaffSerializer,
    StudentOnboardingSerializer,
    StudentSerializer,
    StudentUpdateSerializer,
    StudentWriteSerializer,
)


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


class GoogleAuthView(APIView):
    """Sign in or sign up a student with their Google account.

    - Production: verifies Google Identity Services ID token (`credential`)
      against Google's tokeninfo endpoint and checks `GOOGLE_CLIENT_ID`.
    - Local dev fallback: when `DEBUG=True` and `GOOGLE_CLIENT_ID` is empty,
      accepts `{ email, full_name, dev_mode: true }` so the flow can be tested
      locally before configuring Google Cloud OAuth credentials.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        credential = (request.data.get("credential") or "").strip()
        dev_mode = bool(request.data.get("dev_mode"))

        email = ""
        full_name = ""

        if credential:
            try:
                url = f"https://oauth2.googleapis.com/tokeninfo?{urllib.parse.urlencode({'id_token': credential})}"
                with urllib.request.urlopen(url, timeout=8) as resp:
                    info = json.loads(resp.read().decode("utf-8"))
            except (urllib.error.URLError, urllib.error.HTTPError, ValueError):
                return Response({"detail": "Invalid or expired Google token."}, status=status.HTTP_400_BAD_REQUEST)

            if settings.GOOGLE_CLIENT_ID and info.get("aud") != settings.GOOGLE_CLIENT_ID:
                return Response({"detail": "Google token audience mismatch."}, status=status.HTTP_400_BAD_REQUEST)
            if str(info.get("email_verified", "")).lower() != "true":
                return Response({"detail": "Google email is not verified."}, status=status.HTTP_400_BAD_REQUEST)

            email = (info.get("email") or "").strip().lower()
            full_name = (info.get("name") or "").strip()
        elif dev_mode and settings.DEBUG and not settings.GOOGLE_CLIENT_ID:
            email = (request.data.get("email") or "").strip().lower()
            full_name = (request.data.get("full_name") or "").strip()
            try:
                validate_email(email)
            except DjangoValidationError:
                return Response({"detail": "Please enter a valid Gmail / email address."}, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response(
                {"detail": "Google credential is required. Configure GOOGLE_CLIENT_ID to enable Google Sign-In."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not email:
            return Response({"detail": "Google account did not provide an email."}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.filter(email__iexact=email).first()
        if user and user.is_staff_role:
            return Response(
                {"detail": "This email belongs to a staff account. Please sign in at /admin."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not user:
            base_username = email[:140]
            username = base_username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}_{counter}"
                counter += 1
            first, _, last = (full_name or email.split("@")[0]).partition(" ")
            user = User(
                username=username,
                email=email,
                first_name=first[:150],
                last_name=last[:150],
                role=User.Role.STUDENT,
                is_active=True,
            )
            user.set_unusable_password()
            user.save()
        elif not user.is_active:
            return Response({"detail": "This account is disabled."}, status=status.HTTP_403_FORBIDDEN)

        refresh = LoginSerializer.get_token(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": ProfileSerializer(user).data,
        })


class StudentOnboardingView(APIView):
    """Collect Student ID, Batch, etc. after a student signs in with Google."""

    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request):
        if hasattr(request.user, "student_profile"):
            return Response({"detail": "Student profile is already completed."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = StudentOnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = serializer.save(request.user)
        log_action(request, "onboarding", "students", student.id, new={"student_id": student.student_id, "batch": student.batch_id})
        request.user.refresh_from_db()
        return Response(ProfileSerializer(request.user).data, status=status.HTTP_201_CREATED)


class ActiveBatchListView(APIView):
    """List active batches so students can select their batch during onboarding."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        batches = Batch.objects.filter(is_active=True).order_by("-year", "name")
        return Response(BatchSerializer(batches, many=True).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            return Response({"detail": "Refresh token is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            RefreshToken(refresh).blacklist()
        except TokenError:
            return Response({"detail": "Token is invalid or already blacklisted."}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"detail": "Signed out."})


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(ProfileSerializer(request.user).data)


class StudentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminStaff]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["student_id", "user__first_name", "user__last_name", "user__username", "user__phone"]
    ordering_fields = ["student_id", "created_at", "batch__name"]
    ordering = ["student_id"]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        qs = Student.objects.select_related("user", "batch")
        batch = self.request.query_params.get("batch")
        if batch:
            qs = qs.filter(batch_id=batch)
        active = self.request.query_params.get("dining_active")
        if active in ("true", "false"):
            qs = qs.filter(dining_active=active == "true")
        return qs

    def get_serializer_class(self):
        return StudentWriteSerializer if self.action == "create" else StudentSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = serializer.save()
        log_action(request, "create", "students", student.id, new={"student_id": student.student_id})
        return Response(StudentSerializer(student).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        student = self.get_object()
        serializer = StudentUpdateSerializer(student, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(request, "update", "students", student.id, new=request.data)
        return Response(StudentSerializer(student).data)

    @action(detail=True, methods=["post"], permission_classes=[IsManager])
    def toggle_dining(self, request, pk=None):
        student = self.get_object()
        student.dining_active = not student.dining_active
        student.save(update_fields=["dining_active"])
        log_action(
            request, "toggle_dining", "students", student.id,
            old={"dining_active": not student.dining_active},
            new={"dining_active": student.dining_active},
        )
        return Response(StudentSerializer(student).data)

    @action(detail=True, methods=["get"], permission_classes=[IsManager])
    def overview(self, request, pk=None):
        from apps.dining.services import student_overview

        return Response(student_overview(self.get_object()))


class BatchViewSet(viewsets.ModelViewSet):
    serializer_class = BatchSerializer
    permission_classes = [IsAdminStaff]
    search_fields = ["name"]
    ordering = ["-year", "name"]

    def get_queryset(self):
        qs = Batch.objects.annotate(student_count=Count("students", filter=Q(students__dining_active=True)))
        if self.request.method == "GET" and self.request.user.role == User.Role.STUDENT:
            return Batch.objects.all()
        return qs

    def perform_create(self, serializer):
        batch = serializer.save()
        log_action(self.request, "create", "batches", batch.id, new=serializer.data)

    def perform_update(self, serializer):
        batch = serializer.save()
        log_action(self.request, "update", "batches", batch.id, new=serializer.data)


class StaffViewSet(viewsets.ModelViewSet):
    serializer_class = StaffSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_permissions(self):
        if self.request.user.is_authenticated and self.request.user.role == User.Role.SUPER_ADMIN:
            return [IsAuthenticated()]
        return [IsAuthenticated()]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if request.user.role != User.Role.SUPER_ADMIN:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Only the super admin can manage staff accounts.")

    def get_queryset(self):
        return User.objects.exclude(role=User.Role.STUDENT).order_by("role", "username")

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        log_action(request, "create", "users", response.data.get("id"), new={"username": response.data.get("username")})
        return response

    def partial_update(self, request, *args, **kwargs):
        response = super().partial_update(request, *args, **kwargs)
        log_action(request, "update", "users", response.data.get("id"), new=request.data)
        return response
