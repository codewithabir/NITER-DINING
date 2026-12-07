"""
Dining Financial Management models.
Core accounting rules:
1. All monetary columns use DECIMAL (never float).
2. Student deposits are prepaid liabilities, NOT dining revenue.
3. Student Balance = SUM(CREDIT) - SUM(DEBIT) from `student_transactions`.
4. Meal Rate = Total Monthly Expense / Total Confirmed Meals.
5. Dining Surplus/Deficit = Allocated Meal Charges - Total Dining Expenses.
6. Finalized MonthlyFinancialSummary snapshots are preserved historically.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.students.models import Student


class Deposit(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        MFS = "MFS", "Mobile Financial Service"
        OTHER = "OTHER", "Other"

    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="deposits",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH,
    )
    reference_no = models.CharField(max_length=100, blank=True, default="")
    deposit_date = models.DateField(default=timezone.localdate, db_index=True)
    notes = models.TextField(blank=True, default="")
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_deposits",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "deposits"
        ordering = ["-deposit_date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=Decimal("0.00")),
                name="chk_deposit_amount_positive",
            ),
        ]
        indexes = [
            models.Index(
                fields=["student", "deposit_date"], name="idx_deposit_student_date"
            ),
        ]

    def __str__(self) -> str:
        return f"৳{self.amount} deposit by {self.student.student_id} on {self.deposit_date}"


class ExpenseCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=80, unique=True)
    is_bazar = models.BooleanField(
        default=True,
        help_text="True for daily bazar ingredients; False for utilities/other dining expenses.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "expense_categories"
        ordering = ["name"]
        verbose_name_plural = "Expense Categories"

    def __str__(self) -> str:
        return self.name


class Expense(models.Model):
    category = models.ForeignKey(
        ExpenseCategory,
        on_delete=models.PROTECT,
        related_name="expenses",
    )
    expense_date = models.DateField(default=timezone.localdate, db_index=True)
    description = models.TextField(blank=True, default="")
    total_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    receipt_image = models.ImageField(
        upload_to="receipts/%Y/%m/", null=True, blank=True
    )
    entered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="entered_expenses",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "expenses"
        ordering = ["-expense_date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(total_amount__gte=Decimal("0.00")),
                name="chk_expense_total_non_negative",
            ),
        ]
        indexes = [
            models.Index(
                fields=["expense_date", "category"], name="idx_expense_date_cat"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.expense_date} | {self.category.name} — ৳{self.total_amount}"


class ExpenseItem(models.Model):
    expense = models.ForeignKey(
        Expense,
        on_delete=models.CASCADE,
        related_name="items",
    )
    item_name = models.CharField(max_length=120)
    quantity = models.DecimalField(max_digits=10, decimal_places=3)
    unit = models.CharField(max_length=32, default="kg")
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "expense_items"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=Decimal("0.000")),
                name="chk_expense_item_qty_positive",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=Decimal("0.00")),
                name="chk_expense_item_price_non_neg",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.item_name} ({self.quantity} {self.unit}) = ৳{self.subtotal}"


class MonthlyFinancialSummary(models.Model):
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    total_lunch_meals = models.PositiveIntegerField(default=0)
    total_dinner_meals = models.PositiveIntegerField(default=0)
    total_confirmed_meals = models.PositiveIntegerField(default=0)
    total_bazar_expense = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    total_other_expense = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    total_expense = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    meal_rate = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    total_allocated_charges = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    total_deposits = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    surplus_or_deficit = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    is_finalized = models.BooleanField(default=False, db_index=True)
    finalized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="finalized_summaries",
        null=True,
        blank=True,
    )
    finalized_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "monthly_financial_summaries"
        ordering = ["-year", "-month"]
        verbose_name_plural = "Monthly Financial Summaries"
        constraints = [
            models.UniqueConstraint(
                fields=["year", "month"],
                name="uq_monthly_summary_year_month",
            ),
            models.CheckConstraint(
                condition=Q(month__gte=1, month__lte=12),
                name="chk_monthly_summary_valid_month",
            ),
        ]

    def __str__(self) -> str:
        state = "FINALIZED" if self.is_finalized else "DRAFT"
        return f"{self.year}-{self.month:02d} ({state}) | Rate: ৳{self.meal_rate}"


class StudentTransaction(models.Model):
    """Immutable student ledger. Balance = SUM(CREDIT) - SUM(DEBIT)."""

    class EntryType(models.TextChoices):
        CREDIT = "CREDIT", "Credit"
        DEBIT = "DEBIT", "Debit"

    class Category(models.TextChoices):
        DEPOSIT = "DEPOSIT", "Deposit"
        MEAL_CHARGE = "MEAL_CHARGE", "Monthly Meal Charge"
        REFUND = "REFUND", "Refund"
        ADJUSTMENT = "ADJUSTMENT", "Authorized Adjustment"
        REVERSAL = "REVERSAL", "Reversal"

    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="transactions",
    )
    entry_type = models.CharField(
        max_length=10, choices=EntryType.choices, db_index=True
    )
    category = models.CharField(
        max_length=20, choices=Category.choices, db_index=True
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255)
    deposit = models.OneToOneField(
        Deposit,
        on_delete=models.PROTECT,
        related_name="ledger_entry",
        null=True,
        blank=True,
    )
    monthly_summary = models.ForeignKey(
        MonthlyFinancialSummary,
        on_delete=models.PROTECT,
        related_name="meal_charge_entries",
        null=True,
        blank=True,
    )
    related_transaction = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        related_name="corrections",
        null=True,
        blank=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_student_transactions",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "student_transactions"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=Decimal("0.00")),
                name="chk_student_tx_amount_positive",
            ),
        ]
        indexes = [
            models.Index(
                fields=["student", "created_at"], name="idx_tx_student_created"
            ),
            models.Index(
                fields=["student", "entry_type"], name="idx_tx_student_entry"
            ),
        ]

    def __str__(self) -> str:
        sign = "+" if self.entry_type == self.EntryType.CREDIT else "-"
        return f"{self.student.student_id}: {sign}৳{self.amount} ({self.category})"
