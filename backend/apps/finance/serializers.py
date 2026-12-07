import json
from decimal import Decimal

from rest_framework import serializers

from apps.students.models import Student

from .models import (
    Deposit,
    Expense,
    ExpenseCategory,
    ExpenseItem,
    MonthlyFinancialSummary,
    StudentTransaction,
)


class DepositSerializer(serializers.ModelSerializer):
    student_code = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    batch_name = serializers.CharField(source="student.batch.name", read_only=True)
    payment_method_display = serializers.CharField(
        source="get_payment_method_display", read_only=True
    )
    recorded_by_name = serializers.CharField(source="recorded_by.full_name", read_only=True)

    class Meta:
        model = Deposit
        fields = (
            "id",
            "student",
            "student_code",
            "student_name",
            "batch_name",
            "amount",
            "payment_method",
            "payment_method_display",
            "reference_no",
            "deposit_date",
            "notes",
            "recorded_by",
            "recorded_by_name",
            "created_at",
        )
        read_only_fields = ("id", "recorded_by", "created_at")


class StudentTransactionSerializer(serializers.ModelSerializer):
    student_code = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)

    class Meta:
        model = StudentTransaction
        fields = (
            "id",
            "student",
            "student_code",
            "student_name",
            "entry_type",
            "category",
            "amount",
            "description",
            "deposit",
            "monthly_summary",
            "related_transaction",
            "created_by",
            "created_by_name",
            "created_at",
        )


class AdjustmentCreateSerializer(serializers.Serializer):
    student = serializers.PrimaryKeyRelatedField(queryset=Student.objects.all())
    entry_type = serializers.ChoiceField(choices=StudentTransaction.EntryType.choices)
    category = serializers.ChoiceField(
        choices=[
            (StudentTransaction.Category.REFUND, "Refund"),
            (StudentTransaction.Category.ADJUSTMENT, "Authorized Adjustment"),
            (StudentTransaction.Category.REVERSAL, "Reversal"),
        ]
    )
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01")
    )
    description = serializers.CharField(max_length=255)
    related_transaction = serializers.PrimaryKeyRelatedField(
        queryset=StudentTransaction.objects.all(), required=False, allow_null=True
    )


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = ("id", "name", "slug", "is_bazar", "is_active")


class ExpenseItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseItem
        fields = ("id", "item_name", "quantity", "unit", "unit_price", "subtotal")
        read_only_fields = ("id", "subtotal")


class ExpenseSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    is_bazar = serializers.BooleanField(source="category.is_bazar", read_only=True)
    entered_by_name = serializers.CharField(source="entered_by.full_name", read_only=True)
    items = ExpenseItemSerializer(many=True, read_only=True)

    class Meta:
        model = Expense
        fields = (
            "id",
            "category",
            "category_name",
            "is_bazar",
            "expense_date",
            "description",
            "total_amount",
            "receipt_image",
            "entered_by",
            "entered_by_name",
            "items",
            "created_at",
        )
        read_only_fields = ("id", "total_amount", "entered_by", "created_at")


class ExpenseCreateSerializer(serializers.Serializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=ExpenseCategory.objects.filter(is_active=True)
    )
    expense_date = serializers.DateField()
    description = serializers.CharField(required=False, allow_blank=True, default="")
    receipt_image = serializers.ImageField(required=False, allow_null=True)
    items = serializers.JSONField()

    def validate_items(self, value):
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError as exc:
                raise serializers.ValidationError("Invalid JSON for items.") from exc
        if not isinstance(value, list) or not value:
            raise serializers.ValidationError("Provide at least one expense item.")
        for item in value:
            for key in ("item_name", "quantity", "unit_price"):
                if key not in item:
                    raise serializers.ValidationError(f"Each item must include '{key}'.")
        return value


class MonthlyFinancialSummarySerializer(serializers.ModelSerializer):
    finalized_by_name = serializers.CharField(
        source="finalized_by.full_name", read_only=True, default=None
    )

    class Meta:
        model = MonthlyFinancialSummary
        fields = (
            "id",
            "year",
            "month",
            "total_lunch_meals",
            "total_dinner_meals",
            "total_confirmed_meals",
            "total_bazar_expense",
            "total_other_expense",
            "total_expense",
            "meal_rate",
            "total_allocated_charges",
            "total_deposits",
            "surplus_or_deficit",
            "is_finalized",
            "finalized_by",
            "finalized_by_name",
            "finalized_at",
        )


class FinalizeMonthSerializer(serializers.Serializer):
    year = serializers.IntegerField(min_value=2020, max_value=2100)
    month = serializers.IntegerField(min_value=1, max_value=12)
