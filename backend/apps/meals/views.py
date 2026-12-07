from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Announcement
from apps.core.permissions import IsMealManager, IsStudent
from apps.core.serializers import AnnouncementSerializer
from apps.core.throttling import MealRequestRateThrottle
from apps.finance.services import get_student_financial_summary
from apps.menus.models import MealType, Menu
from apps.menus.serializers import MenuSerializer
from apps.qr_verification.services import issue_token_for_request, revoke_active_tokens
from apps.students.models import Student

from .models import MealRecord, MealRequest
from .serializers import (
    ManualMealEntrySerializer,
    MealRecordSerializer,
    MealRequestSerializer,
    StudentCreateMealRequestSerializer,
)
from .services import (
    approve_meal_request,
    cancel_meal_request,
    create_manual_meal_entry,
    create_student_meal_request,
    reject_meal_request,
)


def _get_student_or_404(user) -> Student:
    return get_object_or_404(Student.objects.select_related("user", "batch"), user=user)


class StudentDashboardView(APIView):
    """Comprehensive Student Portal dashboard derived strictly from request.user."""

    permission_classes = [IsStudent]

    def get(self, request):
        student = _get_student_or_404(request.user)
        today = timezone.localdate()
        now = timezone.now()

        month_records = MealRecord.objects.filter(
            student=student, meal_date__year=today.year, meal_date__month=today.month
        )
        lunch_count = month_records.filter(meal_type__code=MealType.Code.LUNCH).count()
        dinner_count = month_records.filter(meal_type__code=MealType.Code.DINNER).count()

        # Today's meal status for Lunch & Dinner
        today_requests = {
            r.meal_type.code: r
            for r in MealRequest.objects.filter(student=student, meal_date=today).select_related(
                "meal_type"
            )
        }
        today_confirmed = set(
            MealRecord.objects.filter(student=student, meal_date=today).values_list(
                "meal_type__code", flat=True
            )
        )
        today_status = {}
        for code in (MealType.Code.LUNCH, MealType.Code.DINNER):
            req = today_requests.get(code)
            today_status[code.lower()] = {
                "confirmed": code in today_confirmed,
                "request_status": req.status if req else None,
                "request_id": req.id if req else None,
            }

        # Upcoming menus (today & tomorrow)
        upcoming_menus = (
            Menu.objects.filter(is_published=True, meal_date__gte=today)
            .select_related("meal_type", "created_by")
            .prefetch_related("items")
            .order_by("meal_date", "meal_type_id")[:4]
        )

        announcements = (
            Announcement.objects.filter(is_active=True)
            .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))
            .select_related("posted_by")
            .order_by("-created_at")[:5]
        )

        financial = get_student_financial_summary(student, year=today.year, month=today.month)

        return Response(
            {
                "student": {
                    "id": student.id,
                    "student_id": student.student_id,
                    "full_name": student.user.full_name,
                    "email": student.user.email,
                    "batch_name": student.batch.name,
                    "batch_code": student.batch.code,
                    "room_number": student.room_number,
                    "hall_name": student.hall_name,
                    "dining_active": student.dining_active,
                },
                "current_month": {
                    "year": today.year,
                    "month": today.month,
                    "total_meals": lunch_count + dinner_count,
                    "lunch_count": lunch_count,
                    "dinner_count": dinner_count,
                },
                "financial": financial,
                "today_status": today_status,
                "upcoming_menus": MenuSerializer(upcoming_menus, many=True).data,
                "announcements": AnnouncementSerializer(announcements, many=True).data,
            }
        )


class StudentMealRequestListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsStudent]
    throttle_classes = [MealRequestRateThrottle]

    def get_queryset(self):
        student = _get_student_or_404(self.request.user)
        return (
            MealRequest.objects.filter(student=student)
            .select_related("student__user", "student__batch", "meal_type", "reviewed_by")
            .prefetch_related("tokens")
            .order_by("-meal_date", "-requested_at")
        )

    def get_serializer_class(self):
        if self.request.method == "POST":
            return StudentCreateMealRequestSerializer
        return MealRequestSerializer

    def create(self, request, *args, **kwargs):
        student = _get_student_or_404(request.user)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            meal_req = create_student_meal_request(
                student=student,
                meal_date=serializer.validated_data["meal_date"],
                meal_type=serializer.validated_data["meal_type"],
                request=request,
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            MealRequestSerializer(meal_req).data, status=status.HTTP_201_CREATED
        )


class StudentCancelMealRequestView(APIView):
    permission_classes = [IsStudent]

    def post(self, request, pk):
        student = _get_student_or_404(request.user)
        meal_req = get_object_or_404(MealRequest, pk=pk, student=student)
        try:
            cancel_meal_request(
                meal_req, actor=request.user, is_manager_override=False, request=request
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(MealRequestSerializer(meal_req).data)


class StudentMealHistoryView(generics.ListAPIView):
    permission_classes = [IsStudent]
    serializer_class = MealRecordSerializer

    def get_queryset(self):
        student = _get_student_or_404(self.request.user)
        qs = MealRecord.objects.filter(student=student).select_related(
            "student__user", "student__batch", "meal_type", "verified_by"
        )
        year = self.request.query_params.get("year")
        month = self.request.query_params.get("month")
        meal_date = self.request.query_params.get("meal_date")
        if year:
            qs = qs.filter(meal_date__year=year)
        if month:
            qs = qs.filter(meal_date__month=month)
        if meal_date:
            qs = qs.filter(meal_date=meal_date)
        return qs.order_by("-meal_date", "-verified_at")


class ManagerMealRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """Manager interface to filter, approve, reject, cancel, and manage QR tokens for meal requests."""

    permission_classes = [IsMealManager]
    serializer_class = MealRequestSerializer
    filterset_fields = ("status", "meal_date", "meal_type", "student", "student__batch")
    search_fields = ("student__student_id", "student__user__full_name")

    def get_queryset(self):
        return (
            MealRequest.objects.select_related(
                "student__user", "student__batch", "meal_type", "reviewed_by"
            )
            .prefetch_related("tokens")
            .all()
        )

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        meal_req = self.get_object()
        try:
            approve_meal_request(meal_req, reviewer=request.user, request=request)
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(MealRequestSerializer(meal_req).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        meal_req = self.get_object()
        reason = request.data.get("reason", "")
        try:
            reject_meal_request(
                meal_req, reviewer=request.user, reason=reason, request=request
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(MealRequestSerializer(meal_req).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        meal_req = self.get_object()
        try:
            cancel_meal_request(
                meal_req, actor=request.user, is_manager_override=True, request=request
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(MealRequestSerializer(meal_req).data)

    @action(detail=True, methods=["post"], url_path="reissue-token")
    def reissue_token(self, request, pk=None):
        meal_req = self.get_object()
        if meal_req.status != MealRequest.Status.APPROVED:
            return Response(
                {"detail": "Can only reissue a token for an APPROVED request."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if MealRecord.objects.filter(meal_request=meal_req).exists():
            return Response(
                {"detail": "Meal has already been confirmed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token = issue_token_for_request(meal_req, issued_by=request.user, request=request)
        return Response(
            {
                "detail": "New QR token issued successfully.",
                "token_id": token.id,
                "expires_at": token.expires_at,
            }
        )

    @action(detail=True, methods=["post"], url_path="revoke-token")
    def revoke_token(self, request, pk=None):
        meal_req = self.get_object()
        revoked_count = revoke_active_tokens(meal_req)
        return Response(
            {
                "detail": f"Revoked {revoked_count} active token(s).",
                "revoked_count": revoked_count,
            }
        )


class ManagerManualMealEntryView(APIView):
    """Authorized manual meal confirmation by Student ID with mandatory reason & audit trail."""

    permission_classes = [IsMealManager]

    def post(self, request):
        serializer = ManualMealEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = Student.objects.filter(
            student_id__iexact=serializer.validated_data["student_id"].strip()
        ).first()
        if student is None:
            return Response(
                {"detail": "No student found with that Student ID."},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            record = create_manual_meal_entry(
                student=student,
                meal_date=serializer.validated_data["meal_date"],
                meal_type=serializer.validated_data["meal_type"],
                reason=serializer.validated_data["reason"],
                manager=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            MealRecordSerializer(record).data, status=status.HTTP_201_CREATED
        )
