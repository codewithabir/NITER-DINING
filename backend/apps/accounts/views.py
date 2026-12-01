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
    StudentSerializer,
    StudentUpdateSerializer,
    StudentWriteSerializer,
)


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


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
