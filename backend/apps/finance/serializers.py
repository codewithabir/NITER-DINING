from decimal import Decimal
from rest_framework import serializers

from .models import (
    Deposit,
    Expense,
    ExpenseCategory,
    ExpenseItem,
    MonthlyFinancialSummary,
    StudentTransaction,
)


class DepositSerializer(serializers.ModelSerializer):
    student_id = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    batch = serializers.CharField(source="student.batch.name", read_only=True)
    method_display = serializers.CharField(source="get_method_display", read_only=True)
    recorded_by_name = serializers.CharField(source="recorded_by.full_name", read_only=True, default="")

    class Meta:
        model = Deposit
        fields = [
            "id", "student", "student_id", "student_name", "batch", "amount", "method", "method_display",
            "reference", "deposit_date", "note", "recorded_by_name", "created_at",
        ]
        read_only_fields = ["id", "student", "created_at"]


class DepositCreateSerializer(serializers.Serializer):
    student_id = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("1"))
    method = serializers.ChoiceField(choices=Deposit.Method.choices)
    reference = serializers.CharField(max_length=100, required=False, allow_blank=True)
    deposit_date = serializers.DateField()
    note = serializers.CharField(max_length=255, required=False, allow_blank=True)


class StudentTransactionSerializer(serializers.ModelSerializer):
    student_id = serializers.CharField(source="student.student_id", read_only=True)
    kind_display = serializers.CharField(source="get_kind_display", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default="")

    class Meta:
        model = StudentTransaction
        fields = [
            "id", "student_id", "kind", "kind_display", "direction", "amount", "description",
            "created_by_name", "created_at",
        ]


class AdjustmentSerializer(serializers.Serializer):
    student_id = serializers.CharField()
    direction = serializers.ChoiceField(choices=["credit", "debit"])
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("1"))
    description = serializers.CharField(max_length=255, min_length=5)


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = ["id", "name", "description", "is_active"]


class ExpenseItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseItem
        fields = ["id", "name", "quantity", "unit", "unit_price", "subtotal"]
        read_only_fields = ["id", "subtotal"]


class ExpenseSerializer(serializers.ModelSerializer):
    items = ExpenseItemSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default="")
    receipt_url = serializers.SerializerMethodField()

    class Meta:
        model = Expense
        fields = [
            "id", "date", "category", "category_name", "description", "receipt", "receipt_url",
            "total_amount", "items", "created_by_name", "created_at",
        ]
        read_only_fields = ["id", "total_amount", "created_at"]

    def get_receipt_url(self, obj):
        if not obj.receipt:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.receipt.url) if request else obj.receipt.url


class ExpenseCreateSerializer(serializers.Serializer):
    date = serializers.DateField()
    category = serializers.PrimaryKeyRelatedField(queryset=ExpenseCategory.objects.filter(is_active=True))
    description = serializers.CharField(max_length=255, required=False, allow_blank=True)
    items = ExpenseItemSerializer(many=True)


class MonthlySummarySerializer(serializers.ModelSerializer):
    finalized_by_name = serializers.CharField(source="finalized_by.full_name", read_only=True, default="")

    class Meta:
        model = MonthlyFinancialSummary
        fields = [
            "id", "year", "month", "total_lunch_meals", "total_dinner_meals", "total_confirmed_meals",
            "total_expenses", "meal_rate", "total_meal_charges", "total_deposits", "surplus", "status",
            "finalized_by_name", "finalized_at",
        ]


class FinalizeSerializer(serializers.Serializer):
    year = serializers.IntegerField(min_value=2000, max_value=2100)
    month = serializers.IntegerField(min_value=1, max_value=12)
