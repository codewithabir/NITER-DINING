"""Root URL configuration for NITER DINING (/api/v1/)."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.audit.views import AuditLogViewSet
from apps.core.views import (
    ActiveAnnouncementListView,
    AnnouncementAdminViewSet,
    DiningSettingsView,
    HealthCheckView,
)
from apps.finance.views import (
    AdminDashboardView,
    DepositAdminViewSet,
    ExpenseAdminViewSet,
    ExpenseCategoryViewSet,
    FinalizeMonthlyFinancialsView,
    FinancialReportsView,
    LedgerAdjustmentCreateView,
    StudentBalanceView,
    StudentTransactionListView,
)
from apps.meals.views import (
    ManagerManualMealEntryView,
    ManagerMealRequestViewSet,
    StudentCancelMealRequestView,
    StudentDashboardView,
    StudentMealHistoryView,
    StudentMealRequestListCreateView,
)
from apps.menus.views import MealTypeListView, MenuAdminViewSet, StudentMenuView
from apps.qr_verification.views import (
    ManagerVerificationHistoryView,
    ManagerVerifyQRView,
    StudentActiveQRView,
)
from apps.students.views import BatchViewSet, StudentViewSet

admin_router = DefaultRouter()
admin_router.register("students", StudentViewSet, basename="admin-students")
admin_router.register("batches", BatchViewSet, basename="admin-batches")
admin_router.register("menus", MenuAdminViewSet, basename="admin-menus")
admin_router.register("deposits", DepositAdminViewSet, basename="admin-deposits")
admin_router.register("expenses", ExpenseAdminViewSet, basename="admin-expenses")
admin_router.register(
    "expense-categories", ExpenseCategoryViewSet, basename="admin-expense-categories"
)
admin_router.register(
    "announcements", AnnouncementAdminViewSet, basename="admin-announcements"
)
admin_router.register("audit-logs", AuditLogViewSet, basename="admin-audit-logs")

manager_router = DefaultRouter()
manager_router.register(
    "meal-requests", ManagerMealRequestViewSet, basename="manager-meal-requests"
)

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/v1/health/", HealthCheckView.as_view(), name="health-check"),
    path("api/v1/meal-types/", MealTypeListView.as_view(), name="meal-types"),
    path(
        "api/v1/announcements/",
        ActiveAnnouncementListView.as_view(),
        name="active-announcements",
    ),
    # Authentication & Staff Accounts
    path("api/v1/auth/", include("apps.accounts.urls")),
    # Student Portal
    path("api/v1/student/dashboard/", StudentDashboardView.as_view(), name="student-dashboard"),
    path("api/v1/student/menu/", StudentMenuView.as_view(), name="student-menu"),
    path(
        "api/v1/student/meal-requests/",
        StudentMealRequestListCreateView.as_view(),
        name="student-meal-requests",
    ),
    path(
        "api/v1/student/meal-requests/<int:pk>/cancel/",
        StudentCancelMealRequestView.as_view(),
        name="student-meal-request-cancel",
    ),
    path(
        "api/v1/student/meal-history/",
        StudentMealHistoryView.as_view(),
        name="student-meal-history",
    ),
    path("api/v1/student/active-qr/", StudentActiveQRView.as_view(), name="student-active-qr"),
    path(
        "api/v1/student/transactions/",
        StudentTransactionListView.as_view(),
        name="student-transactions",
    ),
    path("api/v1/student/balance/", StudentBalanceView.as_view(), name="student-balance"),
    # Manager & QR Scanner
    path("api/v1/manager/dashboard/", AdminDashboardView.as_view(), name="manager-dashboard"),
    path("api/v1/manager/", include(manager_router.urls)),
    path("api/v1/manager/verify-qr/", ManagerVerifyQRView.as_view(), name="manager-verify-qr"),
    path(
        "api/v1/manager/manual-meal-entry/",
        ManagerManualMealEntryView.as_view(),
        name="manager-manual-meal-entry",
    ),
    path(
        "api/v1/manager/verification-history/",
        ManagerVerificationHistoryView.as_view(),
        name="manager-verification-history",
    ),
    # Administration & Financial Management
    path("api/v1/admin/", include(admin_router.urls)),
    path("api/v1/admin/dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
    path(
        "api/v1/admin/financial-reports/",
        FinancialReportsView.as_view(),
        name="admin-financial-reports",
    ),
    path(
        "api/v1/admin/financial-reports/finalize/",
        FinalizeMonthlyFinancialsView.as_view(),
        name="admin-financial-finalize",
    ),
    path(
        "api/v1/admin/transactions/adjustment/",
        LedgerAdjustmentCreateView.as_view(),
        name="admin-ledger-adjustment",
    ),
    path("api/v1/admin/settings/", DiningSettingsView.as_view(), name="admin-settings"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
