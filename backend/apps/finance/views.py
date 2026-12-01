import json
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Student
from apps.accounts.permissions import IsAdminStaff, IsFinance, IsManagerOrAccountant
from apps.audit.services import log_action
from apps.dining.models import MealType

from .models import Deposit, Expense, ExpenseCategory, MonthlyFinancialSummary, StudentTransaction
from .serializers import StudentTransactionSerializer
from .serializers import (
    AdjustmentSerializer,
    DepositCreateSerializer,
    DepositSerializer,
    ExpenseCategorySerializer,
    ExpenseCreateSerializer,
    ExpenseSerializer,
    FinalizeSerializer,
    MonthlySummarySerializer,
)
from .services import (
    balance_for,
    create_expense,
    finalize_month,
    month_finance,
    student_finance_summary,
    record_adjustment,
    record_deposit,
    ledger_totals,
)


class PaginatedMixin:
    def paginate(self, request, queryset, serializer_class):
        try:
            page = int(request.query_params.get("page", 1))
        except ValueError:
            page = 1
        try:
            page_size = min(int(request.query_params.get("page_size", 25)), 200)
        except ValueError:
            page_size = 25
        page_size = max(page_size, 1)
        start = (page - 1) * page_size
        end = start + page_size
        return {
            "count": queryset.count(),
            "page": page,
            "page_size": page_size,
            "results": serializer_class(queryset[start:end], many=True, context={"request": request}).data,
        }


class StudentBalanceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        student = request.user.student_profile
        totals = ledger_totals(student)
        return Response({"balance": totals["balance"], **totals})


class StudentTransactionsView(PaginatedMixin, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        student = request.user.student_profile
        qs = StudentTransaction.objects.filter(student=student)
        kind = request.query_params.get("kind")
        if kind:
            qs = qs.filter(kind=kind)
        return Response(self.paginate(request, qs, StudentTransactionSerializer))


class StudentDashboardFinanceMixin:
    pass


class DepositListView(PaginatedMixin, APIView):
    permission_classes = [IsManagerOrAccountant]

    def get(self, request):
        qs = Deposit.objects.select_related("student__user", "recorded_by")
        student = request.query_params.get("student")
        if student:
            qs = qs.filter(student__student_id__icontains=student)
        method = request.query_params.get("method")
        if method:
            qs = qs.filter(method=method)
        start = request.query_params.get("start")
        end = request.query_params.get("end")
        if start:
            qs = qs.filter(deposit_date__gte=start)
        if end:
            qs = qs.filter(deposit_date__lte=end)
        return Response(self.paginate(request, qs, DepositSerializer))

    def post(self, request):
        serializer = DepositCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            student = Student.objects.get(student_id=data["student_id"])
        except Student.DoesNotExist:
            return Response({"detail": "Student not found."}, status=status.HTTP_404_NOT_FOUND)
        if not student.dining_active:
            return Response({"detail": "Student dining access is inactive."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            deposit = record_deposit(
                student=student,
                amount=data["amount"],
                method=data["method"],
                deposit_date=data["deposit_date"],
                reference=data.get("reference", ""),
                note=data.get("note", ""),
                user=request.user,
            )
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        log_action(request, "create", "deposits", deposit.id, new={"student_id": student.student_id, "amount": str(data["amount"])})
        return Response(DepositSerializer(deposit, context={"request": request}).data, status=status.HTTP_201_CREATED)


class ExpenseCategoryView(APIView):
    permission_classes = [IsAdminStaff]

    def get(self, request):
        qs = ExpenseCategory.objects.all()
        if request.query_params.get("active") == "true":
            qs = qs.filter(is_active=True)
        return Response(ExpenseCategorySerializer(qs, many=True).data)

    def post(self, request):
        if request.user.role not in ("super_admin", "manager"):
            return Response({"detail": "Only managers can manage expense categories."}, status=status.HTTP_403_FORBIDDEN)
        serializer = ExpenseCategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        log_action(request, "create", "expense_categories", obj.id, new=serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ExpenseListView(PaginatedMixin, APIView):
    permission_classes = [IsAdminStaff]

    def get(self, request):
        qs = Expense.objects.select_related("category", "created_by").prefetch_related("items")
        start = request.query_params.get("start")
        end = request.query_params.get("end")
        if start:
            qs = qs.filter(date__gte=start)
        if end:
            qs = qs.filter(date__lte=end)
        category = request.query_params.get("category")
        if category:
            qs = qs.filter(category_id=category)
        return Response(self.paginate(request, qs, ExpenseSerializer))

    def post(self, request):
        if request.user.role not in ("super_admin", "manager", "accountant"):
            return Response({"detail": "Insufficient permissions."}, status=status.HTTP_403_FORBIDDEN)
        data = request.data
        # items may be passed as a JSON-encoded string when using multipart
        items = data.get("items")
        if isinstance(items, str):
            try:
                items = json.loads(items)
            except json.JSONDecodeError:
                return Response({"detail": "Invalid items JSON."}, status=status.HTTP_400_BAD_REQUEST)
        payload = {
            "date": data.get("date"),
            "category": data.get("category"),
            "description": data.get("description", ""),
            "items": items,
        }
        serializer = ExpenseCreateSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data
        try:
            expense = create_expense(
                data={
                    "date": validated["date"],
                    "category": validated["category"],
                    "description": validated.get("description", ""),
                },
                items=validated["items"],
                user=request.user,
            )
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if "receipt" in request.FILES:
            expense.receipt = request.FILES["receipt"]
            expense.save(update_fields=["receipt"])
        log_action(request, "create", "expenses", expense.id, new={"date": str(expense.date), "total": str(expense.total_amount)})
        return Response(ExpenseSerializer(expense, context={"request": request}).data, status=status.HTTP_201_CREATED)


class AdjustmentView(APIView):
    permission_classes = [IsFinance]

    def post(self, request):
        serializer = AdjustmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            student = Student.objects.get(student_id=data["student_id"])
        except Student.DoesNotExist:
            return Response({"detail": "Student not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            tx = record_adjustment(
                student=student,
                direction=data["direction"],
                amount=data["amount"],
                description=data["description"],
                user=request.user,
            )
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        log_action(request, "adjustment", "student_transactions", tx.id, new={"student_id": student.student_id, "amount": str(data["amount"])})
        return Response(StudentTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)


class FinancialReportView(APIView):
    permission_classes = [IsAdminStaff]

    def get(self, request):
        year = request.query_params.get("year")
        month = request.query_params.get("month")
        if not year or not month:
            now = timezone.localdate()
            year, month = now.year, now.month
        try:
            year, month = int(year), int(month)
        except ValueError:
            return Response({"detail": "Invalid year or month."}, status=status.HTTP_400_BAD_REQUEST)
        data = month_finance(year, month)
        # charts
        from apps.finance.services import financial_charts, meal_charts

        data["charts"] = {
            "daily_meals": meal_charts(30)["daily"],
            "monthly_meals": meal_charts(30)["monthly"],
            "expense_categories": financial_charts()["expense_categories"],
            "monthly_financials": financial_charts()["monthly"],
        }
        return Response(data)


class FinalizeMonthView(APIView):
    permission_classes = [IsFinance]

    def post(self, request):
        serializer = FinalizeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            summary = finalize_month(data["year"], data["month"], request.user)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        log_action(request, "finalize_month", "monthly_financial_summaries", summary.id, new={"year": data["year"], "month": data["month"]})
        return Response(MonthlySummarySerializer(summary).data, status=status.HTTP_201_CREATED)


class MonthlySummaryListView(PaginatedMixin, APIView):
    permission_classes = [IsAdminStaff]

    def get(self, request):
        qs = MonthlyFinancialSummary.objects.all()
        return Response(self.paginate(request, qs, MonthlySummarySerializer))


class StudentFinanceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # student can only read own; admin may pass ?student_id=
        if request.user.role == "student":
            student = request.user.student_profile
        else:
            student_id = request.query_params.get("student_id")
            if not student_id:
                return Response({"detail": "student_id required."}, status=status.HTTP_400_BAD_REQUEST)
            try:
                student = Student.objects.get(student_id=student_id)
            except Student.DoesNotExist:
                return Response({"detail": "Student not found."}, status=status.HTTP_404_NOT_FOUND)
        year = request.query_params.get("year")
        month = request.query_params.get("month")
        data = student_finance_summary(student, int(year) if year else None, int(month) if month else None)
        data["balance"] = balance_for(student)
        data["transactions"] = StudentTransactionSerializer(
            StudentTransaction.objects.filter(student=student)[:50], many=True
        ).data
        data["student_id"] = student.student_id
        data["student_name"] = student.user.full_name
        return Response(data)
