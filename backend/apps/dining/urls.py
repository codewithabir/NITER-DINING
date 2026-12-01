from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AdminAnnouncementViewSet,
    AdminMenuViewSet,
    ManagerMealRequestViewSet,
    ManagerDashboardView,
    ManagerManualMealEntryView,
    ManagerVerificationHistoryView,
    ManagerVerifyQrView,
    StudentActiveQrView,
    StudentCancelRequestView,
    StudentDashboardView,
    StudentIssueQrView,
    StudentMealHistoryView,
    StudentMealRequestListCreateView,
    StudentMenuView,
    ManagerStudentLookupView,
    MealTypeListView,
    AdminMealStatisticsView,
)

router = DefaultRouter()
router.register("admin/menus", AdminMenuViewSet, basename="admin-menus")
router.register("admin/announcements", AdminAnnouncementViewSet, basename="admin-announcements")
router.register("manager/meal-requests", ManagerMealRequestViewSet, basename="manager-meal-requests")

urlpatterns = [
    path("student/dashboard/", StudentDashboardView.as_view(), name="student-dashboard"),
    path("student/menu/", StudentMenuView.as_view(), name="student-menu"),
    path("student/meal-requests/", StudentMealRequestListCreateView.as_view(), name="student-meal-requests"),
    path("student/meal-requests/<int:pk>/cancel/", StudentCancelRequestView.as_view(), name="student-cancel-request"),
    path("student/meal-requests/<int:pk>/qr/", StudentIssueQrView.as_view(), name="student-issue-qr"),
    path("student/active-qr/", StudentActiveQrView.as_view(), name="student-active-qr"),
    path("student/meal-history/", StudentMealHistoryView.as_view(), name="student-meal-history"),
    path("manager/dashboard/", ManagerDashboardView.as_view(), name="manager-dashboard"),
    path("manager/verify-qr/", ManagerVerifyQrView.as_view(), name="manager-verify-qr"),
    path("manager/manual-meal-entry/", ManagerManualMealEntryView.as_view(), name="manager-manual-meal"),
    path("manager/verification-history/", ManagerVerificationHistoryView.as_view(), name="manager-verification-history"),
    path("manager/students/lookup/", ManagerStudentLookupView.as_view(), name="manager-student-lookup"),
    path("admin/meal-types/", MealTypeListView.as_view(), name="admin-meal-types"),
    path("admin/meal-statistics/", AdminMealStatisticsView.as_view(), name="admin-meal-statistics"),
    path("", include(router.urls)),
]
