from datetime import timedelta

from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import Student
from apps.accounts.permissions import IsAdminStaff, IsManager, IsMealStaff, IsStudent
from apps.audit.services import log_action
from apps.finance.services import balance_for, ledger_totals, student_finance_summary

from .models import (
    Announcement,
    MealRecord,
    MealRequest,
    MealType,
    MealVerificationLog,
    Menu,
    Menu as MenuModel,
)
from .serializers import (
    AnnouncementSerializer,
    ManualMealEntrySerializer,
    MealRecordSerializer,
    MealRequestCreateSerializer,
    MealRequestSerializer,
    MealTypeSerializer,
    MenuSerializer,
    MenuWriteSerializer,
    ReviewSerializer,
    VerificationLogSerializer,
    VerifyQrSerializer,
)
from .services import (
    approve_request,
    cancel_request,
    create_meal_request,
    DiningError,
    issue_token,
    manual_meal_entry,
    qr_png_data_url,
    reject_request,
    verify_qr,
)


class StudentDashboardView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        student = request.user.student_profile
        now = timezone.localdate()
        year, month = now.year, now.month
        start = now.replace(day=1)
        end = (start.replace(month=start.month % 12 + 1, year=start.year + (start.month == 12))) - timedelta(days=1)
        records = MealRecord.objects.filter(student=student, meal_date__gte=start, meal_date__lte=end)
        lunch = records.filter(meal_type__code="LUNCH").count()
        dinner = records.filter(meal_type__code="DINNER").count()
        today_records = MealRecord.objects.filter(student=student, meal_date=now)
        today_status = {
            "lunch": "confirmed" if today_records.filter(meal_type__code="LUNCH").exists() else "not confirmed",
            "dinner": "confirmed" if today_records.filter(meal_type__code="DINNER").exists() else "not confirmed",
        }
        upcoming_menus = Menu.objects.filter(
            date__gte=now, date__lte=now + timedelta(days=3), is_published=True
        ).select_related("meal_type").prefetch_related("items").order_by("date", "meal_type__service_start")
        upcoming_requests = MealRequest.objects.filter(
            student=student, meal_date__gte=now, meal_date__lte=now + timedelta(days=7)
        ).select_related("meal_type")
        announcements = Announcement.objects.filter(is_active=True).order_by("-published_at")[:5]
        finance = student_finance_summary(student, year, month)
        return Response(
            {
                "student": {
                    "full_name": request.user.full_name,
                    "student_id": student.student_id,
                    "batch": student.batch.name,
                    "department": student.department,
                    "session": student.session,
                    "dining_active": student.dining_active,
                },
                "meals": {
                    "month_total": lunch + dinner,
                    "lunch": lunch,
                    "dinner": dinner,
                },
                "finance": {
                    "balance": balance_for(student),
                    "total_deposits": finance["total_deposits"],
                    "total_meal_charges": finance["total_meal_charges"],
                    "monthly_rate": finance["monthly_rate"],
                    "monthly_charge": finance["monthly_charge"],
                },
                "today_status": today_status,
                "upcoming_menus": MenuSerializer(upcoming_menus, many=True).data,
                "upcoming_requests": MealRequestSerializer(upcoming_requests, many=True).data,
                "announcements": AnnouncementSerializer(announcements, many=True).data,
            }
        )


class StudentMenuView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        start = timezone.localdate()
        end = start + timedelta(days=7)
        date_param = request.query_params.get("date")
        if date_param:
            try:
                start = end = __import__("datetime").date.fromisoformat(date_param)
            except ValueError:
                pass
        menus = Menu.objects.filter(date__gte=start, date__lte=end, is_published=True).select_related("meal_type").prefetch_related("items").order_by("date", "meal_type__service_start")
        return Response(MenuSerializer(menus, many=True).data)


class StudentMealRequestListCreateView(APIView):
    permission_classes = [IsStudent]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "qr_issue"

    def get(self, request):
        qs = MealRequest.objects.filter(student=request.user.student_profile).select_related("meal_type", "token")
        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        date_filter = request.query_params.get("date")
        if date_filter:
            qs = qs.filter(meal_date=date_filter)
        month = request.query_params.get("month")
        if month:
            try:
                year, mon = month.split("-")
                qs = qs.filter(meal_date__year=int(year), meal_date__month=int(mon))
            except ValueError:
                pass
        return Response(MealRequestSerializer(qs, many=True).data)

    def post(self, request):
        serializer = MealRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = request.user.student_profile
        try:
            req = create_meal_request(student, serializer.validated_data["meal_date"], serializer.validated_data["meal_type"])
        except DiningError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=exc.status_code)
        log_action(request, "create", "meal_requests", req.id, new={"student_id": student.student_id, "date": str(req.meal_date)})
        return Response(MealRequestSerializer(req).data, status=status.HTTP_201_CREATED)


class StudentCancelRequestView(APIView):
    permission_classes = [IsStudent]

    def post(self, request, pk):
        student = request.user.student_profile
        try:
            req = MealRequest.objects.get(pk=pk, student=student)
        except MealRequest.DoesNotExist:
            return Response({"detail": "Request not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            req = cancel_request(req)
        except DiningError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=exc.status_code)
        log_action(request, "cancel", "meal_requests", req.id)
        return Response(MealRequestSerializer(req).data)


class StudentIssueQrView(APIView):
    permission_classes = [IsStudent]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "qr_issue"

    def post(self, request, pk):
        student = request.user.student_profile
        try:
            req = MealRequest.objects.get(pk=pk, student=student)
        except MealRequest.DoesNotExist:
            return Response({"detail": "Request not found."}, status=status.HTTP_404_NOT_FOUND)
        if req.status != MealRequest.Status.APPROVED:
            return Response({"detail": "Only approved requests can produce a QR code."}, status=status.HTTP_400_BAD_REQUEST)
        if hasattr(req, "meal_record"):
            return Response({"detail": "This meal has already been verified."}, status=status.HTTP_409_CONFLICT)
        token, raw = issue_token(req, request.user)
        log_action(request, "issue_qr", "meal_tokens", token.id, new={"request_id": req.id})
        return Response(
            {
                "token": raw,
                "qr_data_url": qr_png_data_url(raw),
                "expires_at": token.expires_at,
                "meal_date": req.meal_date,
                "meal_type": req.meal_type.code,
                "meal_type_name": req.meal_type.name,
                "service_start": req.meal_type.service_start,
                "service_end": req.meal_type.service_end,
            }
        )


class StudentActiveQrView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        student = request.user.student_profile
        now = timezone.localdate()
        qs = MealRequest.objects.filter(
            student=student, status=MealRequest.Status.APPROVED, meal_date__gte=now
        ).select_related("meal_type", "token")
        data = []
        for req in qs:
            token = getattr(req, "token", None)
            data.append(
                {
                    "request_id": req.id,
                    "meal_date": req.meal_date,
                    "meal_type": req.meal_type.code,
                    "meal_type_name": req.meal_type.name,
                    "token_status": "none" if not token else ("used" if token.used_at else ("revoked" if token.revoked_at else ("expired" if token.expires_at <= timezone.now() else "active"))),
                    "expires_at": token.expires_at if token else None,
                }
            )
        return Response(data)


class StudentMealHistoryView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        student = request.user.student_profile
        qs = MealRecord.objects.filter(student=student).select_related("meal_type", "verified_by")
        month = request.query_params.get("month")
        if month:
            try:
                year, mon = month.split("-")
                qs = qs.filter(meal_date__year=int(year), meal_date__month=int(mon))
            except ValueError:
                pass
        date_param = request.query_params.get("date")
        if date_param:
            qs = qs.filter(meal_date=date_param)
        return Response(MealRecordSerializer(qs, many=True).data)


class StudentTransactionsView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        from apps.finance.serializers import StudentTransactionSerializer

        student = request.user.student_profile
        qs = StudentTransaction.objects.filter(student=student)
        kind = request.query_params.get("kind")
        if kind:
            qs = qs.filter(kind=kind)
        return Response(StudentTransactionSerializer(qs, many=True).data)


class StudentBalanceView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        student = request.user.student_profile
        return Response({"balance": balance_for(student)})


# ---------------------------------------------------------------------------
# Manager views
# ---------------------------------------------------------------------------
class ManagerDashboardView(APIView):
    permission_classes = [IsMealStaff]

    def get(self, request):
        from apps.finance.services import dashboard_stats, meal_charts

        stats = dashboard_stats()
        charts = meal_charts(30)
        pending = MealRequest.objects.filter(status=MealRequest.Status.PENDING).count()
        return Response(
            {
                **stats,
                "pending_requests": pending,
                "charts": charts,
                "financial_charts": __import__("apps.finance.services", fromlist=["financial_charts"]).financial_charts(),
            }
        )


class ManagerMealRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [IsMealStaff]
    serializer_class = MealRequestSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        qs = MealRequest.objects.select_related("student__user", "student__batch", "meal_type", "token")
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        meal_type = self.request.query_params.get("meal_type")
        if meal_type:
            qs = qs.filter(meal_type__code=meal_type)
        date_filter = self.request.query_params.get("date")
        if date_filter:
            qs = qs.filter(meal_date=date_filter)
        month = self.request.query_params.get("month")
        if month:
            try:
                year, mon = month.split("-")
                qs = qs.filter(meal_date__year=int(year), meal_date__month=int(mon))
            except ValueError:
                pass
        batch = self.request.query_params.get("batch")
        if batch:
            qs = qs.filter(student__batch_id=batch)
        student = self.request.query_params.get("student")
        if student:
            qs = qs.filter(
                Q(student__student_id__icontains=student)
                | Q(student__user__first_name__icontains=student)
                | Q(student__user__last_name__icontains=student)
            )
        return qs.order_by("-meal_date", "meal_type__service_start")

    def partial_update(self, request, *args, **kwargs):
        return Response({"detail": "Use approve/reject actions."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    @staticmethod
    def _review(request, pk, approve):
        try:
            req = MealRequest.objects.get(pk=pk)
        except MealRequest.DoesNotExist:
            return Response({"detail": "Request not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        note = serializer.validated_data.get("note", "")
        try:
            if approve:
                req = approve_request(req, request.user, note)
            else:
                req = reject_request(req, request.user, note)
        except DiningError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=exc.status_code)
        log_action(request, "approve" if approve else "reject", "meal_requests", req.id, new={"status": req.status})
        return Response(MealRequestSerializer(req).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._review(request, pk, True)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._review(request, pk, False)

    @action(detail=True, methods=["post"])
    def reissue_token(self, request, pk=None):
        try:
            req = MealRequest.objects.get(pk=pk)
        except MealRequest.DoesNotExist:
            return Response({"detail": "Request not found."}, status=status.HTTP_404_NOT_FOUND)
        if req.status != MealRequest.Status.APPROVED:
            return Response({"detail": "Only approved requests can have tokens."}, status=status.HTTP_400_BAD_REQUEST)
        if hasattr(req, "meal_record"):
            return Response({"detail": "Meal already verified."}, status=status.HTTP_409_CONFLICT)
        token, raw = issue_token(req, request.user)
        log_action(request, "reissue_token", "meal_tokens", token.id, new={"request_id": req.id})
        return Response(
            {
                "token": raw,
                "qr_data_url": qr_png_data_url(raw),
                "expires_at": token.expires_at,
            }
        )

    @action(detail=True, methods=["post"])
    def revoke_token(self, request, pk=None):
        try:
            req = MealRequest.objects.get(pk=pk)
        except MealRequest.DoesNotExist:
            return Response({"detail": "Request not found."}, status=status.HTTP_404_NOT_FOUND)
        updated = MealToken.objects.filter(request=req, used_at__isnull=True, revoked_at__isnull=True).update(
            revoked_at=timezone.now()
        )
        log_action(request, "revoke_token", "meal_tokens", req.id, new={"revoked": updated})
        return Response({"detail": "Token revoked.", "revoked": updated})


class ManagerVerifyQrView(APIView):
    permission_classes = [IsMealStaff]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "qr_verify"

    def post(self, request):
        serializer = VerifyQrSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ip = request.META.get("REMOTE_ADDR")
        try:
            student, record, token = verify_qr(serializer.validated_data["token"], request.user, ip=ip)
        except DiningError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=exc.status_code)
        return Response(
            {
                "detail": "Meal confirmed successfully.",
                "student": {
                    "id": student.id,
                    "student_id": student.student_id,
                    "full_name": student.user.full_name,
                    "batch": student.batch.name,
                },
                "meal": MealRecordSerializer(record).data,
            }
        )


class ManagerManualMealEntryView(APIView):
    permission_classes = [IsMealStaff]

    def post(self, request):
        serializer = ManualMealEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            student = Student.objects.get(student_id=data["student_id"])
        except Student.DoesNotExist:
            return Response({"detail": "Student not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            record = manual_meal_entry(
                student=student,
                meal_date=data["meal_date"],
                meal_type=data["meal_type"],
                user=request.user,
                reason=data["reason"],
                ip=request.META.get("REMOTE_ADDR"),
            )
        except DiningError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=exc.status_code)
        log_action(request, "manual_meal_entry", "meal_records", record.id, new={"student_id": student.student_id})
        return Response(MealRecordSerializer(record).data, status=status.HTTP_201_CREATED)


class ManagerVerificationHistoryView(APIView):
    permission_classes = [IsMealStaff]

    def get(self, request):
        qs = MealVerificationLog.objects.select_related("student", "scanned_by")
        result = request.query_params.get("result")
        if result:
            qs = qs.filter(result=result)
        date_param = request.query_params.get("date")
        if date_param:
            qs = qs.filter(created_at__date=date_param)
        return Response(VerificationLogSerializer(qs[:200], many=True).data)


class ManagerStudentLookupView(APIView):
    permission_classes = [IsMealStaff]

    def get(self, request):
        student_id = request.query_params.get("student_id")
        if not student_id:
            return Response({"detail": "student_id required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            student = Student.objects.select_related("user", "batch").get(student_id=student_id)
        except Student.DoesNotExist:
            return Response({"detail": "Student not found."}, status=status.HTTP_404_NOT_FOUND)
        today = timezone.localdate()
        today_meals = {
            "lunch": MealRecord.objects.filter(student=student, meal_date=today, meal_type__code="LUNCH").exists(),
            "dinner": MealRecord.objects.filter(student=student, meal_date=today, meal_type__code="DINNER").exists(),
        }
        from apps.finance.services import balance_for

        return Response(
            {
                "id": student.id,
                "student_id": student.student_id,
                "full_name": student.user.full_name,
                "batch": student.batch.name,
                "dining_active": student.dining_active,
                "balance": balance_for(student),
                "today_meals": today_meals,
            }
        )


# ---------------------------------------------------------------------------
# Admin views
# ---------------------------------------------------------------------------
class AdminMenuViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminStaff]
    serializer_class = MenuWriteSerializer
    queryset = Menu.objects.select_related("meal_type").prefetch_related("items").order_by("-date", "meal_type__service_start")

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return MenuSerializer
        return MenuWriteSerializer

    def perform_create(self, serializer):
        menu = serializer.save(created_by=self.request.user)
        log_action(self.request, "create", "menus", menu.id, new={"date": str(menu.date), "meal_type": menu.meal_type.code})

    def perform_update(self, serializer):
        menu = serializer.save()
        log_action(self.request, "update", "menus", menu.id, new={"date": str(menu.date)})

    def destroy(self, request, *args, **kwargs):
        menu = self.get_object()
        if menu.is_published:
            return Response({"detail": "Published menus cannot be deleted."}, status=status.HTTP_400_BAD_REQUEST)
        log_action(request, "delete", "menus", menu.id)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        try:
            menu = Menu.objects.get(pk=pk)
        except Menu.DoesNotExist:
            return Response({"detail": "Menu not found."}, status=status.HTTP_404_NOT_FOUND)
        menu.is_published = True
        menu.save(update_fields=["is_published"])
        log_action(request, "publish", "menus", menu.id)
        return Response(MenuSerializer(menu).data)


class AdminAnnouncementViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminStaff]
    serializer_class = AnnouncementSerializer
    queryset = Announcement.objects.all().order_by("-published_at")

    def perform_create(self, serializer):
        obj = serializer.save(created_by=self.request.user)
        log_action(self.request, "create", "announcements", obj.id)


class MealTypeListView(APIView):
    permission_classes = [IsAdminStaff]

    def get(self, request):
        return Response(MealTypeSerializer(MealType.objects.filter(is_active=True), many=True).data)


class AdminMealStatisticsView(APIView):
    permission_classes = [IsAdminStaff]

    def get(self, request):
        from apps.finance.services import meal_charts, financial_charts

        return Response(
            {
                "meal_charts": meal_charts(30),
                "financial_charts": financial_charts(),
            }
        )
