"""Financial domain services.

Rules enforced here (never in the frontend):
  * Deposits are student credits (prepaid liability), not dining income.
  * Meal charge = confirmed meals x monthly meal rate.
  * Meal rate = monthly dining expenses / total confirmed meals.
  * Balance = total ledger credits - total ledger debits.
  * Finalized monthly summaries are immutable snapshots; charges are written once.
"""
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.accounts.models import Student
from apps.dining.models import MealRecord, MealType

from .models import Deposit, Expense, ExpenseCategory, MonthlyFinancialSummary, StudentTransaction

ZERO = Decimal("0.00")
MONEY = Decimal("0.01")


class FinanceError(Exception):
    def __init__(self, message, code="invalid", status_code=400):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def money(value):
    return Decimal(value or 0).quantize(MONEY, rounding=ROUND_HALF_UP)


def month_bounds(year, month):
    start = date(year, month, 1)
    end = date(year + (month == 12), (month % 12) + 1, 1) - timedelta(days=1)
    return start, end


def current_period():
    today = timezone.localdate()
    return today.year, today.month


# ---------------------------------------------------------------------------
# Ledger
# ---------------------------------------------------------------------------
def add_transaction(student, kind, direction, amount, description, user=None, summary=None, deposit=None):
    amount = money(amount)
    if amount <= 0:
        raise FinanceError("Transaction amount must be positive.")
    return StudentTransaction.objects.create(
        student=student,
        kind=kind,
        direction=direction,
        amount=amount,
        description=description,
        summary=summary,
        deposit=deposit,
        created_by=user,
    )


def balance_for(student):
    agg = StudentTransaction.objects.filter(student=student).aggregate(
        credits=Sum("amount", filter=Q(direction=StudentTransaction.Direction.CREDIT)),
        debits=Sum("amount", filter=Q(direction=StudentTransaction.Direction.DEBIT)),
    )
    return money((agg["credits"] or 0) - (agg["debits"] or 0))


def ledger_totals(student):
    agg = StudentTransaction.objects.filter(student=student).aggregate(
        deposits=Sum("amount", filter=Q(kind=StudentTransaction.Kind.DEPOSIT, direction="credit")),
        charges=Sum("amount", filter=Q(kind=StudentTransaction.Kind.MEAL_CHARGE, direction="debit")),
        credits=Sum("amount", filter=Q(direction="credit")),
        debits=Sum("amount", filter=Q(direction="debit")),
    )
    return {
        "total_deposits": money(agg["deposits"]),
        "total_meal_charges": money(agg["charges"]),
        "balance": money((agg["credits"] or 0) - (agg["debits"] or 0)),
    }


@transaction.atomic
def record_deposit(student, amount, method, deposit_date, reference="", note="", user=None):
    amount = money(amount)
    if amount <= 0:
        raise FinanceError("Deposit amount must be greater than zero.")
    deposit = Deposit.objects.create(
        student=student,
        amount=amount,
        method=method,
        deposit_date=deposit_date,
        reference=reference,
        note=note,
        recorded_by=user,
    )
    add_transaction(
        student,
        StudentTransaction.Kind.DEPOSIT,
        StudentTransaction.Direction.CREDIT,
        amount,
        f"Deposit ({deposit.get_method_display()})",
        user,
        deposit=deposit,
    )
    return deposit


@transaction.atomic
def record_adjustment(student, direction, amount, description, user=None, kind="adjustment"):
    if direction not in ("credit", "debit"):
        raise FinanceError("Direction must be credit or debit.")
    return add_transaction(student, kind, direction, amount, description, user)


# ---------------------------------------------------------------------------
# Expenses
# ---------------------------------------------------------------------------
@transaction.atomic
def create_expense(data, items, user):
    if not items:
        raise FinanceError("At least one expense item is required.")
    from .models import ExpenseItem

    expense = Expense.objects.create(created_by=user, **data)
    for item in items:
        ExpenseItem.objects.create(
            expense=expense,
            name=item["name"],
            quantity=Decimal(str(item["quantity"])),
            unit=item.get("unit", "kg"),
            unit_price=Decimal(str(item["unit_price"])),
        )
    expense.refresh_from_db()
    expense.recalculate_total()
    expense.refresh_from_db()
    return expense


def expense_total(start, end):
    return money(
        Expense.objects.filter(date__gte=start, date__lte=end).aggregate(total=Sum("total_amount"))["total"] or 0
    )


# ---------------------------------------------------------------------------
# Meals and rates
# ---------------------------------------------------------------------------
def meal_counts(start, end, batch_id=None, student=None):
    qs = MealRecord.objects.filter(meal_date__gte=start, meal_date__lte=end)
    if batch_id:
        qs = qs.filter(student__batch_id=batch_id)
    if student:
        qs = qs.filter(student=student)
    rows = qs.values("meal_type__code").annotate(count=Count("id"))
    by_code = {row["meal_type__code"]: row["count"] for row in rows}
    lunch = by_code.get("LUNCH", 0)
    dinner = by_code.get("DINNER", 0)
    total = lunch + dinner
    return {"lunch": lunch, "dinner": dinner, "total": total}


def meal_rate_for(year, month):
    start, end = month_bounds(year, month)
    total_expenses = expense_total(start, end)
    meals = meal_counts(start, end)["total"]
    if meals == 0:
        return ZERO, total_expenses, 0
    return money(total_expenses / Decimal(meals)), total_expenses, meals


def month_finance(year, month):
    start, end = month_bounds(year, month)
    counts = meal_counts(start, end)
    rate, expenses, meals = meal_rate_for(year, month)
    summary = MonthlyFinancialSummary.objects.filter(year=year, month=month).first()
    if summary:
        allocated = summary.total_meal_charges
    else:
        allocated = money(rate * Decimal(counts["total"]))
    deposits = money(
        Deposit.objects.filter(deposit_date__gte=start, deposit_date__lte=end).aggregate(t=Sum("amount"))["t"] or 0
    )
    return {
        "year": year,
        "month": month,
        "period": f"{year}-{month:02d}",
        "total_confirmed_meals": counts["total"],
        "total_lunch_meals": counts["lunch"],
        "total_dinner_meals": counts["dinner"],
        "total_expenses": money(expenses),
        "meal_rate": rate,
        "total_meal_charges": money(allocated),
        "total_deposits": deposits,
        "surplus": money(Decimal(allocated) - money(expenses)),
        "finalized": bool(summary),
        "summary_id": summary.id if summary else None,
        "finalized_at": summary.finalized_at if summary else None,
    }


def student_finance_summary(student, year=None, month=None):
    if not year or not month:
        year, month = current_period()
    start, end = month_bounds(year, month)
    totals = ledger_totals(student)
    counts = meal_counts(start, end, student=student)
    rate, _, _ = meal_rate_for(year, month)
    monthly_charge = money(rate * Decimal(counts["total"]))
    monthly_deposits = money(
        Deposit.objects.filter(student=student, deposit_date__gte=start, deposit_date__lte=end).aggregate(
            t=Sum("amount")
        )["t"]
        or 0
    )
    history = []
    for i in range(5, -1, -1):
        idx = month - i
        py, pm = (year - 1, idx + 12) if idx <= 0 else (year, idx)
        s, e = month_bounds(py, pm)
        c = meal_counts(s, e, student=student)
        summary_row = MonthlyFinancialSummary.objects.filter(year=py, month=pm).first()
        p_rate = summary_row.meal_rate if summary_row else meal_rate_for(py, pm)[0]
        history.append(
            {
                "period": f"{py}-{pm:02d}",
                "meals": c["total"],
                "charge": money(Decimal(p_rate) * Decimal(c["total"])),
                "rate": money(p_rate),
            }
        )
    return {
        **totals,
        "monthly_meals": counts["total"],
        "monthly_lunch": counts["lunch"],
        "monthly_dinner": counts["dinner"],
        "monthly_rate": rate,
        "monthly_charge": monthly_charge,
        "monthly_deposits": monthly_deposits,
        "history": history,
        "period": f"{year}-{month:02d}",
    }


# ---------------------------------------------------------------------------
# Monthly finalization
# ---------------------------------------------------------------------------
@transaction.atomic
def finalize_month(year, month, user):
    if not 1 <= month <= 12:
        raise FinanceError("Month must be between 1 and 12.")
    existing = MonthlyFinancialSummary.objects.select_for_update().filter(year=year, month=month).first()
    if existing:
        raise FinanceError(
            "This month is already finalized. Use an authorized adjustment instead of rewriting history.",
            code="already_finalized",
            status_code=409,
        )

    start, end = month_bounds(year, month)
    counts = meal_counts(start, end)
    expenses = expense_total(start, end)
    rate = money(expenses / Decimal(counts["total"])) if counts["total"] else ZERO
    deposits = money(
        Deposit.objects.filter(deposit_date__gte=start, deposit_date__lte=end).aggregate(t=Sum("amount"))["t"] or 0
    )

    per_student = (
        MealRecord.objects.filter(meal_date__gte=start, meal_date__lte=end)
        .values("student_id")
        .annotate(qty=Count("id"))
    )
    allocated = money(rate * Decimal(counts["total"]))
    summary = MonthlyFinancialSummary.objects.create(
        year=year,
        month=month,
        total_lunch_meals=counts["lunch"],
        total_dinner_meals=counts["dinner"],
        total_confirmed_meals=counts["total"],
        total_expenses=expenses,
        meal_rate=rate,
        total_meal_charges=allocated,
        total_deposits=deposits,
        surplus=money(allocated - expenses),
        finalized_by=user,
        finalized_at=timezone.now(),
    )
    for row in per_student:
        if row["qty"] <= 0:
            continue
        charge = money(rate * Decimal(row["qty"]))
        add_transaction(
            Student.objects.get(pk=row["student_id"]),
            StudentTransaction.Kind.MEAL_CHARGE,
            StudentTransaction.Direction.DEBIT,
            charge,
            f"Meal charge for {year}-{month:02d} ({row['qty']} meals @ ৳{rate})",
            user,
            summary=summary,
        )
    return summary


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------
def dashboard_stats():
    year, month = current_period()
    start, end = month_bounds(year, month)
    today = timezone.localdate()
    today_counts = meal_counts(today, today)
    month_counts = meal_counts(start, end)
    rate, expenses, meals = meal_rate_for(year, month)
    deposits = money(Deposit.objects.aggregate(t=Sum("amount"))["t"] or 0)
    allocated = money(rate * Decimal(month_counts["total"]))
    return {
        "total_students": Student.objects.count(),
        "active_dining_students": Student.objects.filter(dining_active=True).count(),
        "today_lunch": today_counts["lunch"],
        "today_dinner": today_counts["dinner"],
        "meals_this_month": month_counts["total"],
        "today_expenses": expense_total(today, today),
        "month_expenses": expenses,
        "meal_rate": rate,
        "total_deposits": deposits,
        "month_surplus": money(allocated - expenses),
        "month_allocated_charges": allocated,
    }


def meal_charts(days=30):
    end = timezone.localdate()
    start = end - timedelta(days=days - 1)
    rows = (
        MealRecord.objects.filter(meal_date__gte=start, meal_date__lte=end)
        .values("meal_date", "meal_type__code")
        .annotate(count=Count("id"))
    )
    bucket = {}
    for row in rows:
        key = row["meal_date"].isoformat()
        bucket.setdefault(key, {"date": key, "LUNCH": 0, "DINNER": 0, "total": 0})
        bucket[key][row["meal_type__code"]] = row["count"]
        bucket[key]["total"] += row["count"]
    series = []
    for i in range(days):
        d = (start + timedelta(days=i)).isoformat()
        series.append(bucket.get(d, {"date": d, "LUNCH": 0, "DINNER": 0, "total": 0}))

    monthly = (
        MealRecord.objects.annotate(period=TruncMonth("meal_date"))
        .values("period", "meal_type__code")
        .annotate(count=Count("id"))
        .order_by("period")
    )
    mbucket = {}
    for row in monthly:
        key = row["period"].strftime("%Y-%m")
        mbucket.setdefault(key, {"period": key, "LUNCH": 0, "DINNER": 0, "total": 0})
        mbucket[key][row["meal_type__code"]] = row["count"]
        mbucket[key]["total"] += row["count"]
    return {"daily": series, "monthly": list(mbucket.values())[-12:]}


def financial_charts():
    today = timezone.localdate()
    categories = (
        Expense.objects.filter(date__year=today.year, date__month=today.month)
        .values("category__name")
        .annotate(total=Sum("total_amount"))
        .order_by("-total")
    )
    months = []
    for i in range(5, -1, -1):
        idx = today.month - i
        y, m = (today.year - 1, idx + 12) if idx <= 0 else (today.year, idx)
        start, end = month_bounds(y, m)
        counts = meal_counts(start, end)
        exp = expense_total(start, end)
        summary_row = MonthlyFinancialSummary.objects.filter(year=y, month=m).first()
        rate = summary_row.meal_rate if summary_row else (money(exp / Decimal(counts["total"])) if counts["total"] else ZERO)
        allocated = summary_row.total_meal_charges if summary_row else money(rate * Decimal(counts["total"]))
        months.append(
            {
                "period": f"{y}-{m:02d}",
                "expenses": money(exp),
                "allocated": money(allocated),
                "meals": counts["total"],
                "rate": money(rate),
            }
        )
    return {
        "expense_categories": [
            {"category": row["category__name"], "total": money(row["total"])} for row in categories
        ],
        "monthly": months,
    }
