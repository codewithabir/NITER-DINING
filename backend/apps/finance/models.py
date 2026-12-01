from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Sum

from apps.accounts.models import Student


class Deposit(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        BANK = "bank_transfer", "Bank Transfer"
        MFS = "mfs", "Mobile Financial Service"
        OTHER = "other", "Other"

    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="deposits")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=Method.choices)
    reference = models.CharField(max_length=100, blank=True)
    deposit_date = models.DateField(db_index=True)
    note = models.CharField(max_length=255, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="recorded_deposits")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-deposit_date", "-id"]
        constraints = [models.CheckConstraint(check=models.Q(amount__gt=0), name="deposit_amount_positive")]

    def __str__(self):
        return f"{self.student.student_id} +{self.amount}"


class StudentTransaction(models.Model):
    """Double-entry style ledger. Credits increase the student's prepaid balance."""

    class Kind(models.TextChoices):
        DEPOSIT = "deposit", "Deposit"
        MEAL_CHARGE = "meal_charge", "Meal charge"
        REFUND = "refund", "Refund"
        ADJUSTMENT = "adjustment", "Adjustment"
        REVERSAL = "reversal", "Reversal"

    class Direction(models.TextChoices):
        CREDIT = "credit", "Credit"
        DEBIT = "debit", "Debit"

    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="transactions")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    direction = models.CharField(max_length=10, choices=Direction.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255)
    deposit = models.ForeignKey(Deposit, null=True, blank=True, on_delete=models.PROTECT, related_name="transactions")
    summary = models.ForeignKey(
        "MonthlyFinancialSummary", null=True, blank=True, on_delete=models.PROTECT, related_name="transactions"
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "created_at"])]
        constraints = [
            models.CheckConstraint(check=models.Q(amount__gt=0), name="transaction_amount_positive"),
            models.UniqueConstraint(fields=["summary", "student", "kind"], name="uniq_summary_student_kind"),
        ]

    def __str__(self):
        sign = "+" if self.direction == "credit" else "-"
        return f"{self.student.student_id} {sign}{self.amount} ({self.kind})"


class ExpenseCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "expense categories"

    def __str__(self):
        return self.name


class Expense(models.Model):
    date = models.DateField(db_index=True)
    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT, related_name="expenses")
    description = models.CharField(max_length=255, blank=True)
    receipt = models.ImageField(upload_to="receipts/%Y/%m/", null=True, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="expenses")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
        indexes = [models.Index(fields=["date", "category"])]

    def recalculate_total(self, save=True):
        total = self.items.aggregate(total=Sum("subtotal"))["total"] or 0
        self.total_amount = total
        if save:
            Expense.objects.filter(pk=self.pk).update(total_amount=total)
        return total

    def __str__(self):
        return f"{self.date} {self.category.name} ৳{self.total_amount}"


class ExpenseItem(models.Model):
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=120)
    quantity = models.DecimalField(max_digits=10, decimal_places=3, validators=[MinValueValidator(0.001)])
    unit = models.CharField(max_length=30, default="kg")
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]
        constraints = [models.CheckConstraint(check=models.Q(quantity__gt=0), name="expense_item_qty_positive")]

    def save(self, *args, **kwargs):
        self.subtotal = (self.quantity * self.unit_price).quantize(__import__("decimal").Decimal("0.01"))
        super().save(*args, **kwargs)
        if self.expense_id:
            self.expense.recalculate_total()

    def delete(self, *args, **kwargs):
        expense = self.expense
        super().delete(*args, **kwargs)
        if expense.pk:
            expense.recalculate_total()

    def __str__(self):
        return f"{self.name} x{self.quantity}{self.unit}"


class MonthlyFinancialSummary(models.Model):
    class Status(models.TextChoices):
        FINALIZED = "finalized", "Finalized"
        REVERSED = "reversed", "Reversed"

    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    total_lunch_meals = models.PositiveIntegerField(default=0)
    total_dinner_meals = models.PositiveIntegerField(default=0)
    total_confirmed_meals = models.PositiveIntegerField(default=0)
    total_expenses = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    meal_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_meal_charges = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_deposits = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    surplus = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.FINALIZED)
    finalized_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    finalized_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-year", "-month"]
        constraints = [models.UniqueConstraint(fields=["year", "month"], name="uniq_financial_summary_period")]

    def __str__(self):
        return f"{self.year}-{self.month:02d} summary"
