from rest_framework.permissions import BasePermission


class RolePermission(BasePermission):
    """Base class for role checks. Super admin always passes."""

    roles: tuple = ()

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        return user.role == "super_admin" or user.role in self.roles


class IsStudent(RolePermission):
    roles = ("student",)


class IsManager(RolePermission):
    roles = ("manager",)


class IsMealStaff(RolePermission):
    """Can verify meals, scan QR and make manual entries."""

    roles = ("manager", "meal_manager")


class IsFinance(RolePermission):
    roles = ("accountant",)


class IsAdminStaff(RolePermission):
    """Any back-office role (excludes students)."""

    roles = ("manager", "accountant", "meal_manager")


class IsManagerOrAccountant(RolePermission):
    roles = ("manager", "accountant")
