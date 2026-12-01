from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    ActiveBatchListView,
    BatchViewSet,
    GoogleAuthView,
    LoginView,
    LogoutView,
    ProfileView,
    StaffViewSet,
    StudentOnboardingView,
    StudentViewSet,
)
from apps.audit.views import AuditLogListView

router = DefaultRouter()
router.register("admin/students", StudentViewSet, basename="admin-students")
router.register("admin/batches", BatchViewSet, basename="admin-batches")
router.register("admin/staff", StaffViewSet, basename="admin-staff")

urlpatterns = [
    path("admin/audit-logs/", AuditLogListView.as_view(), name="admin-audit-logs"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/google/", GoogleAuthView.as_view(), name="google-login"),
    path("auth/student-onboarding/", StudentOnboardingView.as_view(), name="student-onboarding"),
    path("auth/batches/", ActiveBatchListView.as_view(), name="active-batches"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/profile/", ProfileView.as_view(), name="profile"),
    path("", include(router.urls)),
]
