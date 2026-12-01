from django.urls import path

from .views import (
    AdjustmentView,
    DepositListView,
    ExpenseCategoryView,
    ExpenseListView,
    FinalizeMonthView,
    FinancialReportView,
    MonthlySummaryListView,
    StudentBalanceView,
    StudentFinanceView,
    StudentTransactionsView,
)

urlpatterns = [
    path("student/transactions/", StudentTransactionsView.as_view(), name="student-transactions"),
    path("student/balance/", StudentBalanceView.as_view(), name="student-balance"),
    path("student/finance/", StudentFinanceView.as_view(), name="student-finance"),
    path("admin/deposits/", DepositListView.as_view(), name="admin-deposits"),
    path("admin/expenses/", ExpenseListView.as_view(), name="admin-expenses"),
    path("admin/expense-categories/", ExpenseCategoryView.as_view(), name="admin-expense-categories"),
    path("admin/adjustments/", AdjustmentView.as_view(), name="admin-adjustments"),
    path("admin/financial-reports/", FinancialReportView.as_view(), name="admin-financial-reports"),
    path("admin/financial-reports/finalize/", FinalizeMonthView.as_view(), name="admin-finalize-month"),
    path("admin/financial-summaries/", MonthlySummaryListView.as_view(), name="admin-financial-summaries"),
    path("admin/student-finance/", StudentFinanceView.as_view(), name="admin-student-finance"),
]
