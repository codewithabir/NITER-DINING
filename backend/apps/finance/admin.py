from django.contrib import admin

from .models import (
    Deposit,
    Expense,
    ExpenseCategory,
    ExpenseItem,
    MonthlyFinancialSummary,
    StudentTransaction,
)


class ExpenseItemInline(admin.TabularInline):
    model = ExpenseItem
    extra = 1


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("expense_date", "category", "total_amount", "entered_by")
    list_filter = ("category", "expense_date")
    inlines = [ExpenseItemInline]


admin.site.register(Deposit)
admin.site.register(ExpenseCategory)
admin.site.register(MonthlyFinancialSummary)
admin.site.register(StudentTransaction)
