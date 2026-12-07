from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAccountant, IsAnyAdminStaff, IsStudent
from apps.meals.models import MealRecord, MealRequest
from apps.menus.models import MealType
from apps.students.models import Student

from .models import (
    Deposit,
    Expense,
    ExpenseCategory,
    MonthlyFinancialSummary,
    StudentTransaction,
)
from .serializers import (
    AdjustmentCreateSerializer,
    DepositSerializer,
    ExpenseCategorySerializer,
    ExpenseCreateSerializer,
    ExpenseSerializer,
    FinalizeMonthSerializer,
    MonthlyFinancialSummarySerializer,
    StudentTransactionSerializer,
)
from .services import (
    calculate_monthly_metrics,
    create_expense_with_items,
    create_student_adjustment,
    finalize_monthly_financials,
    get_student_financial_summary,
    record_student_deposit,
)


# ─── Student Financial Endpoints (Strict Self-Only Access) ───


class StudentBalanceView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        student = get_object_or_404(Student, user=request.user)
        return Response(get_student_financial_summary(student))


class StudentTransactionListView(generics.ListAPIView):
    permission_classes = [IsStudent]
    serializer_class = StudentTransactionSerializer
    filterset_fields = ("entry_type", "category")

    def get_queryset(self):
        student = get_object_or_404(Student, user=self.request.user)
        return StudentTransaction.objects.filter(student=student).select_related(
            "student__user", "created_by"
        )


# ─── Admin / Accountant Financial Endpoints ───


class DepositAdminViewSet(viewsets.ModelViewSet):
    serializer_class = DepositSerializer
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ("student", "payment_method", "deposit_date")
    search_fields = ("student__student_id", "student__user__full_name", "reference_no")

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAnyAdminStaff()]
        return [IsAccountant()]

    def get_queryset(self):
        return Deposit.objects.select_related(
            "student__user", "student__batch", "recorded_by"
        ).all()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            deposit = record_student_deposit(
                student=serializer.validated_data["student"],
                amount=serializer.validated_data["amount"],
                payment_method=serializer.validated_data["payment_method"],
                reference_no=serializer.validated_data.get("reference_no", ""),
                deposit_date=serializer.validated_data.get(
                    "deposit_date", timezone.localdate()
                ),
                notes=serializer.validated_data.get("notes", ""),
                recorded_by=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            DepositSerializer(deposit).data, status=status.HTTP_201_CREATED
        )


class ExpenseCategoryViewSet(viewsets.ModelViewSet):
    queryset = ExpenseCategory.objects.all()
    serializer_class = ExpenseCategorySerializer
    pagination_class = None

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAnyAdminStaff()]
        return [IsAccountant()]


class ExpenseAdminViewSet(viewsets.ModelViewSet):
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ("category", "expense_date", "category__is_bazar")
    search_fields = ("description", "category__name", "items__item_name")

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAnyAdminStaff()]
        return [IsAccountant()]

    def get_queryset(self):
        return (
            Expense.objects.select_related("category", "entered_by")
            .prefetch_related("items")
            .all()
        )

    def get_serializer_class(self):
        if self.action == "create":
            return ExpenseCreateSerializer
        return ExpenseSerializer

    def create(self, request, *args, **kwargs):
        serializer = ExpenseCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            expense = create_expense_with_items(
                category=serializer.validated_data["category"],
                expense_date=serializer.validated_data["expense_date"],
                description=serializer.validated_data.get("description", ""),
                items=serializer.validated_data["items"],
                receipt_image=serializer.validated_data.get("receipt_image"),
                entered_by=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            ExpenseSerializer(expense).data, status=status.HTTP_201_CREATED
        )


class LedgerAdjustmentCreateView(APIView):
    """Super Admin / Accountant posts authorized refund, adjustment, or reversal."""

    permission_classes = [IsAccountant]

    def post(self, request):
        serializer = AdjustmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            tx = create_student_adjustment(
                student=serializer.validated_data["student"],
                entry_type=serializer.validated_data["entry_type"],
                category=serializer.validated_data["category"],
                amount=serializer.validated_data["amount"],
                description=serializer.validated_data["description"],
                related_transaction=serializer.validated_data.get("related_transaction"),
                actor=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            StudentTransactionSerializer(tx).data, status=status.HTTP_201_CREATED
        )


class FinancialReportsView(APIView):
    """Returns selected month metrics, category breakdown, and historical monthly summaries."""

    permission_classes = [IsAnyAdminStaff]

    def get(self, request):
        today = timezone.localdate()
        year = int(request.query_params.get("year", today.year))
        month = int(request.query_params.get("month", today.month))

        current_report = calculate_monthly_metrics(year, month)

        category_breakdown = list(
            Expense.objects.filter(expense_date__year=year, expense_date__month=month)
            .values("category__name", "category__is_bazar")
            .annotate(total=Sum("total_amount"))
            .order_by("-total")
        )

        # Last 6 months trend
        trend = []
        y, m = year, month
        for _ in range(6):
            metrics = calculate_monthly_metrics(y, m)
            trend.append(
                {
                    "period": f"{y}-{m:02d}",
                    "total_expense": float(metrics["total_expense"]),
                    "total_meals": metrics["total_confirmed_meals"],
                    "meal_rate": float(metrics["meal_rate"]),
                    "total_deposits": float(metrics["total_deposits"]),
                    "surplus_or_deficit": float(metrics["surplus_or_deficit"]),
                }
            )
            m -= 1
            if m == 0:
                m = 12
                y -= 1
        trend.reverse()

        historical = MonthlyFinancialSummarySerializer(
            MonthlyFinancialSummary.objects.select_related("finalized_by").all()[:12],
            many=True,
        ).data

        return Response(
            {
                "selected_period": current_report,
                "expense_by_category": [
                    {
                        "category": row["category__name"],
                        "is_bazar": row["category__is_bazar"],
                        "total": float(row["total"] or 0),
                    }
                    for row in category_breakdown
                ],
                "six_month_trend": trend,
                "historical_summaries": historical,
            }
        )


class FinalizeMonthlyFinancialsView(APIView):
    permission_classes = [IsAccountant]

    def post(self, request):
        serializer = FinalizeMonthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            summary = finalize_monthly_financials(
                year=serializer.validated_data["year"],
                month=serializer.validated_data["month"],
                actor=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages[0] if exc.messages else str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            MonthlyFinancialSummarySerializer(summary).data,
            status=status.HTTP_200_OK,
        )


class AdminDashboardView(APIView):
    """
    Consolidated Admin / Manager Dashboard KPIs + chart datasets for Recharts.
    """

    permission_classes = [IsAnyAdminStaff]

    def get(self, request):
        today = timezone.localdate()
        total_students = Student.objects.count()
        active_students = Student.objects.filter(dining_active=True).count()

        today_lunch = MealRecord.objects.filter(
            meal_date=today, meal_type__code=MealType.Code.LUNCH
        ).count()
        today_dinner = MealRecord.objects.filter(
            meal_date=today, meal_type__code=MealType.Code.DINNER
        ).count()
        pending_requests = MealRequest.objects.filter(
            status=MealRequest.Status.PENDING
        ).count()

        today_bazar = (
            Expense.objects.filter(
                expense_date=today, category__is_bazar=True
            ).aggregate(s=Sum("total_amount"))["s"]
            or Decimal("0.00")
        )

        month_metrics = calculate_monthly_metrics(today.year, today.month)

        # Last 14 days daily meal consumption (Lunch vs Dinner)
        start_14 = today - timedelta(days=13)
        daily_rows = (
            MealRecord.objects.filter(meal_date__gte=start_14, meal_date__lte=today)
            .values("meal_date")
            .annotate(
                lunch=Count("id", filter=Q(meal_type__code=MealType.Code.LUNCH)),
                dinner=Count("id", filter=Q(meal_type__code=MealType.Code.DINNER)),
                total=Count("id"),
            )
            .order_by("meal_date")
        )
        daily_map = {row["meal_date"]: row for row in daily_rows}
        daily_meals = []
        for offset in range(14):
            d = start_14 + timedelta(days=offset)
            row = daily_map.get(d, {"lunch": 0, "dinner": 0, "total": 0})
            daily_meals.append(
                {
                    "date": d.strftime("%b %d"),
                    "lunch": row["lunch"],
                    "dinner": row["dinner"],
                    "total": row["total"],
                }
            )

        # Expense distribution for current month
        expense_dist = list(
            Expense.objects.filter(
                expense_date__year=today.year, expense_date__month=today.month
            )
            .values("category__name")
            .annotate(value=Sum("total_amount"))
            .order_by("-value")
        )

        # 6-month trend for meals & expenses
        monthly_trend = []
        y, m = today.year, today.month
        for _ in range(6):
            mm = calculate_monthly_metrics(y, m)
            monthly_trend.append(
                {
                    "period": f"{y}-{m:02d}",
                    "meals": mm["total_confirmed_meals"],
                    "lunch": mm["total_lunch_meals"],
                    "dinner": mm["total_dinner_meals"],
                    "expenses": float(mm["total_expense"]),
                    "deposits": float(mm["total_deposits"]),
                    "meal_rate": float(mm["meal_rate"]),
                }
            )
            m -= 1
            if m == 0:
                m = 12
                y -= 1
        monthly_trend.reverse()

        return Response(
            {
                "kpis": {
                    "total_students": total_students,
                    "active_students": active_students,
                    "today_lunch_count": today_lunch,
                    "today_dinner_count": today_dinner,
                    "pending_requests": pending_requests,
                    "total_meals_this_month": month_metrics["total_confirmed_meals"],
                    "today_bazar_expense": str(today_bazar),
                    "current_month_expense": month_metrics["total_expense"],
                    "current_meal_rate": month_metrics["meal_rate"],
                    "total_student_deposits": month_metrics["total_deposits"],
                    "monthly_surplus_or_deficit": month_metrics["surplus_or_deficit"],
                },
                "charts": {
                    "daily_meals": daily_meals,
                    "lunch_vs_dinner": [
                        {"name": "Lunch", "value": month_metrics["total_lunch_meals"]},
                        {"name": "Dinner", "value": month_metrics["total_dinner_meals"]},
                    ],
                    "expense_distribution": [
                        {"name": row["category__name"], "value": float(row["value"] or 0)}
                        for row in expense_dist
                    ],
                    "monthly_trend": monthly_trend,
                },
            }
        )
