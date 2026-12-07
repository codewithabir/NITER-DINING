"""
Dining Financial Management Service Layer.
Strict accounting guarantees:
- All arithmetic uses Python Decimal with ROUND_HALF_UP.
- Deposits are prepaid student funds (CREDIT in student_transactions), never dining revenue.
- Student Balance = SUM(CREDIT) - SUM(DEBIT).
- Meal Rate = Total Monthly Dining Expense / Total Confirmed Meals.
- Surplus/Deficit = Allocated Meal Charges - Total Dining Expenses.
- Finalized MonthlyFinancialSummary snapshots are immutable.
"""
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.audit.services import log_audit_event
from apps.meals.models import MealRecord
from apps.menus.models import MealType
from apps.students.models import Student

from .models import (
    Deposit,
    Expense,
    ExpenseCategory,
    ExpenseItem,
    MonthlyFinancialSummary,
    StudentTransaction,
)

TWO_PLACES = Decimal("0.01")


def quantize_money(value: Decimal) -> Decimal:
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def get_student_balance(student: Student) -> Decimal:
    agg = StudentTransaction.objects.filter(student=student).aggregate(
        credits=Sum("amount", filter=Q(entry_type=StudentTransaction.EntryType.CREDIT)),
        debits=Sum("amount", filter=Q(entry_type=StudentTransaction.EntryType.DEBIT)),
    )
    credits = agg["credits"] or Decimal("0.00")
    debits = agg["debits"] or Decimal("0.00")
    return quantize_money(credits - debits)


def calculate_monthly_metrics(year: int, month: int) -> dict:
    """
    Return either the immutable finalized snapshot (if finalized)
    or a live server-calculated view for the given (year, month).
    """
    existing = MonthlyFinancialSummary.objects.filter(year=year, month=month).first()
    if existing and existing.is_finalized:
        return {
            "id": existing.id,
            "year": existing.year,
            "month": existing.month,
            "total_lunch_meals": existing.total_lunch_meals,
            "total_dinner_meals": existing.total_dinner_meals,
            "total_confirmed_meals": existing.total_confirmed_meals,
            "total_bazar_expense": str(existing.total_bazar_expense),
            "total_other_expense": str(existing.total_other_expense),
            "total_expense": str(existing.total_expense),
            "meal_rate": str(existing.meal_rate),
            "total_allocated_charges": str(existing.total_allocated_charges),
            "total_deposits": str(existing.total_deposits),
            "surplus_or_deficit": str(existing.surplus_or_deficit),
            "is_finalized": True,
            "finalized_at": existing.finalized_at,
            "finalized_by_name": existing.finalized_by.full_name
            if existing.finalized_by
            else None,
        }

    records = MealRecord.objects.filter(meal_date__year=year, meal_date__month=month)
    lunch_meals = records.filter(meal_type__code=MealType.Code.LUNCH).count()
    dinner_meals = records.filter(meal_type__code=MealType.Code.DINNER).count()
    total_meals = lunch_meals + dinner_meals

    expenses = Expense.objects.filter(expense_date__year=year, expense_date__month=month)
    bazar_exp = (
        expenses.filter(category__is_bazar=True).aggregate(s=Sum("total_amount"))["s"]
        or Decimal("0.00")
    )
    other_exp = (
        expenses.filter(category__is_bazar=False).aggregate(s=Sum("total_amount"))["s"]
        or Decimal("0.00")
    )
    total_exp = quantize_money(bazar_exp + other_exp)

    if total_meals > 0:
        meal_rate = quantize_money(total_exp / Decimal(total_meals))
    else:
        meal_rate = Decimal("0.00")

    allocated = quantize_money(meal_rate * Decimal(total_meals))
    surplus_or_deficit = quantize_money(allocated - total_exp)

    total_deposits = (
        Deposit.objects.filter(deposit_date__year=year, deposit_date__month=month).aggregate(
            s=Sum("amount")
        )["s"]
        or Decimal("0.00")
    )

    return {
        "id": existing.id if existing else None,
        "year": year,
        "month": month,
        "total_lunch_meals": lunch_meals,
        "total_dinner_meals": dinner_meals,
        "total_confirmed_meals": total_meals,
        "total_bazar_expense": str(quantize_money(bazar_exp)),
        "total_other_expense": str(quantize_money(other_exp)),
        "total_expense": str(total_exp),
        "meal_rate": str(meal_rate),
        "total_allocated_charges": str(allocated),
        "total_deposits": str(quantize_money(total_deposits)),
        "surplus_or_deficit": str(surplus_or_deficit),
        "is_finalized": False,
        "finalized_at": None,
        "finalized_by_name": None,
    }


def get_student_financial_summary(
    student: Student, year: int | None = None, month: int | None = None
) -> dict:
    today = timezone.localdate()
    target_year = year or today.year
    target_month = month or today.month

    tx_agg = StudentTransaction.objects.filter(student=student).aggregate(
        total_credits=Sum(
            "amount", filter=Q(entry_type=StudentTransaction.EntryType.CREDIT)
        ),
        total_debits=Sum(
            "amount", filter=Q(entry_type=StudentTransaction.EntryType.DEBIT)
        ),
        total_deposits=Sum(
            "amount",
            filter=Q(
                entry_type=StudentTransaction.EntryType.CREDIT,
                category=StudentTransaction.Category.DEPOSIT,
            ),
        ),
        total_meal_charges=Sum(
            "amount",
            filter=Q(
                entry_type=StudentTransaction.EntryType.DEBIT,
                category=StudentTransaction.Category.MEAL_CHARGE,
            ),
        ),
    )

    total_credits = quantize_money(tx_agg["total_credits"] or Decimal("0.00"))
    total_debits = quantize_money(tx_agg["total_debits"] or Decimal("0.00"))
    total_deposits = quantize_money(tx_agg["total_deposits"] or Decimal("0.00"))
    total_meal_charges = quantize_money(tx_agg["total_meal_charges"] or Decimal("0.00"))
    other_adjustments = quantize_money(
        (total_credits - total_deposits) - (total_debits - total_meal_charges)
    )
    balance = quantize_money(total_credits - total_debits)

    month_metrics = calculate_monthly_metrics(target_year, target_month)
    current_rate = Decimal(month_metrics["meal_rate"])
    student_month_meals = MealRecord.objects.filter(
        student=student, meal_date__year=target_year, meal_date__month=target_month
    ).count()
    estimated_month_charge = quantize_money(current_rate * Decimal(student_month_meals))

    # Historical finalized months for this student
    finalized_summaries = MonthlyFinancialSummary.objects.filter(is_finalized=True).order_by(
        "-year", "-month"
    )[:12]
    monthly_history = []
    for summary in finalized_summaries:
        meals_cnt = MealRecord.objects.filter(
            student=student, meal_date__year=summary.year, meal_date__month=summary.month
        ).count()
        charged = quantize_money(summary.meal_rate * Decimal(meals_cnt))
        monthly_history.append(
            {
                "year": summary.year,
                "month": summary.month,
                "confirmed_meals": meals_cnt,
                "meal_rate": str(summary.meal_rate),
                "meal_charge": str(charged),
                "is_finalized": True,
            }
        )

    return {
        "total_deposits": str(total_deposits),
        "total_meal_charges": str(total_meal_charges),
        "other_adjustments": str(other_adjustments),
        "total_credits": str(total_credits),
        "total_debits": str(total_debits),
        "current_balance": str(balance),
        "current_month_year": target_year,
        "current_month": target_month,
        "current_month_meal_rate": str(current_rate),
        "current_month_confirmed_meals": student_month_meals,
        "current_month_estimated_charge": str(estimated_month_charge),
        "current_month_is_finalized": month_metrics["is_finalized"],
        "monthly_history": monthly_history,
    }


@transaction.atomic
def record_student_deposit(
    *,
    student: Student,
    amount: Decimal,
    payment_method: str,
    reference_no: str,
    deposit_date,
    notes: str,
    recorded_by,
    request=None,
) -> Deposit:
    amount = quantize_money(amount)
    if amount <= Decimal("0.00"):
        raise ValidationError("Deposit amount must be greater than zero.")

    deposit = Deposit.objects.create(
        student=student,
        amount=amount,
        payment_method=payment_method,
        reference_no=reference_no or "",
        deposit_date=deposit_date,
        notes=notes or "",
        recorded_by=recorded_by,
    )

    desc = f"Dining Deposit ({deposit.get_payment_method_display()})"
    if reference_no:
        desc += f" — Ref: {reference_no}"

    StudentTransaction.objects.create(
        student=student,
        entry_type=StudentTransaction.EntryType.CREDIT,
        category=StudentTransaction.Category.DEPOSIT,
        amount=amount,
        description=desc,
        deposit=deposit,
        created_by=recorded_by,
    )

    log_audit_event(
        actor=recorded_by,
        action="RECORD_DEPOSIT",
        target_table="deposits",
        target_id=deposit.pk,
        new_values={
            "student_id": student.student_id,
            "amount": str(amount),
            "payment_method": payment_method,
            "deposit_date": str(deposit_date),
        },
        request=request,
    )
    return deposit


@transaction.atomic
def create_student_adjustment(
    *,
    student: Student,
    entry_type: str,
    category: str,
    amount: Decimal,
    description: str,
    related_transaction=None,
    actor,
    request=None,
) -> StudentTransaction:
    amount = quantize_money(amount)
    if amount <= Decimal("0.00"):
        raise ValidationError("Adjustment amount must be greater than zero.")
    if category == StudentTransaction.Category.DEPOSIT:
        raise ValidationError("Use the Deposit module to record student deposits.")

    tx = StudentTransaction.objects.create(
        student=student,
        entry_type=entry_type,
        category=category,
        amount=amount,
        description=description.strip(),
        related_transaction=related_transaction,
        created_by=actor,
    )
    log_audit_event(
        actor=actor,
        action="CREATE_LEDGER_ADJUSTMENT",
        target_table="student_transactions",
        target_id=tx.pk,
        new_values={
            "student_id": student.student_id,
            "entry_type": entry_type,
            "category": category,
            "amount": str(amount),
            "description": tx.description,
        },
        request=request,
    )
    return tx


@transaction.atomic
def create_expense_with_items(
    *,
    category: ExpenseCategory,
    expense_date,
    description: str,
    items: list[dict],
    receipt_image=None,
    entered_by,
    request=None,
) -> Expense:
    # Protect finalized historical months from silent modifications
    if MonthlyFinancialSummary.objects.filter(
        year=expense_date.year, month=expense_date.month, is_finalized=True
    ).exists():
        raise ValidationError(
            f"Cannot add expenses to finalized period {expense_date.year}-{expense_date.month:02d}."
        )

    if not items:
        raise ValidationError("An expense must include at least one itemized line.")

    expense = Expense.objects.create(
        category=category,
        expense_date=expense_date,
        description=description or "",
        total_amount=Decimal("0.00"),
        receipt_image=receipt_image,
        entered_by=entered_by,
    )

    total = Decimal("0.00")
    item_objs = []
    for item in items:
        qty = Decimal(str(item["quantity"]))
        unit_price = quantize_money(Decimal(str(item["unit_price"])))
        if qty <= Decimal("0"):
            raise ValidationError("Item quantity must be positive.")
        if unit_price < Decimal("0"):
            raise ValidationError("Item unit price cannot be negative.")
        subtotal = quantize_money(qty * unit_price)
        total += subtotal
        item_objs.append(
            ExpenseItem(
                expense=expense,
                item_name=item["item_name"].strip(),
                quantity=qty,
                unit=item.get("unit", "kg").strip() or "unit",
                unit_price=unit_price,
                subtotal=subtotal,
            )
        )

    ExpenseItem.objects.bulk_create(item_objs)
    expense.total_amount = quantize_money(total)
    expense.save(update_fields=["total_amount", "updated_at"])

    log_audit_event(
        actor=entered_by,
        action="CREATE_EXPENSE",
        target_table="expenses",
        target_id=expense.pk,
        new_values={
            "category": category.name,
            "expense_date": str(expense_date),
            "total_amount": str(expense.total_amount),
            "item_count": len(item_objs),
        },
        request=request,
    )
    return expense


@transaction.atomic
def finalize_monthly_financials(
    *, year: int, month: int, actor, request=None
) -> MonthlyFinancialSummary:
    """
    Finalize a monthly billing period:
    1. Locks the MonthlyFinancialSummary row for (year, month).
    2. Computes meal_rate = total_expense / total_confirmed_meals.
    3. Debits each student's ledger for (student_confirmed_meals * meal_rate).
    4. Stores an immutable historical snapshot with surplus_or_deficit = allocated - total_expense.
    """
    summary, _ = MonthlyFinancialSummary.objects.select_for_update().get_or_create(
        year=year, month=month
    )
    if summary.is_finalized:
        raise ValidationError(
            f"Financial period {year}-{month:02d} is already finalized. "
            "Use an authorized adjustment/reversal for corrections."
        )

    metrics = calculate_monthly_metrics(year, month)
    meal_rate = Decimal(metrics["meal_rate"])
    total_expense = Decimal(metrics["total_expense"])

    # Aggregate confirmed meals per student for the period
    student_meal_counts = (
        MealRecord.objects.filter(meal_date__year=year, meal_date__month=month)
        .values("student_id")
        .annotate(meal_count=Count("id"))
    )

    total_allocated = Decimal("0.00")
    tx_to_create = []
    for row in student_meal_counts:
        count = row["meal_count"]
        charge = quantize_money(meal_rate * Decimal(count))
        if charge > Decimal("0.00"):
            total_allocated += charge
            tx_to_create.append(
                StudentTransaction(
                    student_id=row["student_id"],
                    entry_type=StudentTransaction.EntryType.DEBIT,
                    category=StudentTransaction.Category.MEAL_CHARGE,
                    amount=charge,
                    description=(
                        f"Monthly Meal Charge ({year}-{month:02d}): "
                        f"{count} confirmed meals × ৳{meal_rate}"
                    ),
                    monthly_summary=summary,
                    created_by=actor,
                )
            )

    if tx_to_create:
        StudentTransaction.objects.bulk_create(tx_to_create)

    total_allocated = quantize_money(total_allocated)
    surplus_or_deficit = quantize_money(total_allocated - total_expense)

    summary.total_lunch_meals = metrics["total_lunch_meals"]
    summary.total_dinner_meals = metrics["total_dinner_meals"]
    summary.total_confirmed_meals = metrics["total_confirmed_meals"]
    summary.total_bazar_expense = Decimal(metrics["total_bazar_expense"])
    summary.total_other_expense = Decimal(metrics["total_other_expense"])
    summary.total_expense = total_expense
    summary.meal_rate = meal_rate
    summary.total_allocated_charges = total_allocated
    summary.total_deposits = Decimal(metrics["total_deposits"])
    summary.surplus_or_deficit = surplus_or_deficit
    summary.is_finalized = True
    summary.finalized_by = actor
    summary.finalized_at = timezone.now()
    summary.save()

    log_audit_event(
        actor=actor,
        action="FINALIZE_MONTHLY_FINANCIALS",
        target_table="monthly_financial_summaries",
        target_id=summary.pk,
        new_values={
            "year": year,
            "month": month,
            "total_confirmed_meals": summary.total_confirmed_meals,
            "total_expense": str(summary.total_expense),
            "meal_rate": str(summary.meal_rate),
            "total_allocated_charges": str(summary.total_allocated_charges),
            "surplus_or_deficit": str(summary.surplus_or_deficit),
            "students_billed": len(tx_to_create),
        },
        request=request,
    )
    return summary
