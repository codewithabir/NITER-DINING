from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ChangePasswordView,
    GoogleAuthView,
    GoogleCompleteSignupView,
    LoginView,
    LogoutView,
    ProfileView,
    PublicBatchListView,
    RefreshView,
    StaffUserViewSet,
)

router = DefaultRouter()
router.register("staff", StaffUserViewSet, basename="staff-users")

urlpatterns = [
    path("login/", LoginView.as_view(), name="auth-login"),
    path("google/", GoogleAuthView.as_view(), name="auth-google"),
    path("google/complete-signup/", GoogleCompleteSignupView.as_view(), name="auth-google-complete"),
    path("batches/", PublicBatchListView.as_view(), name="auth-public-batches"),
    path("refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("profile/", ProfileView.as_view(), name="auth-profile"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("", include(router.urls)),
]
