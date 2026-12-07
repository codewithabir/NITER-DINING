"""
Role-Based Access Control (RBAC) permission classes for NITER DINING.
Every API endpoint must enforce role permissions on the backend.
"""
from rest_framework.permissions import BasePermission


class RolePermission(BasePermission):
    """Base permission that checks whether request.user.role is in allowed_roles."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        return user.role in self.allowed_roles


class IsSuperAdmin(RolePermission):
    allowed_roles = ("SUPER_ADMIN",)


class IsDiningManager(RolePermission):
    allowed_roles = ("SUPER_ADMIN", "DINING_MANAGER")


class IsAccountant(RolePermission):
    allowed_roles = ("SUPER_ADMIN", "ACCOUNTANT")


class IsMealManager(RolePermission):
    allowed_roles = ("SUPER_ADMIN", "DINING_MANAGER", "MEAL_MANAGER")


class IsAnyAdminStaff(RolePermission):
    """Any administrative/managerial staff role (excludes students)."""

    allowed_roles = ("SUPER_ADMIN", "DINING_MANAGER", "ACCOUNTANT", "MEAL_MANAGER")


class IsStudent(RolePermission):
    allowed_roles = ("STUDENT",)


def allow_roles(*roles: str):
    """Factory to create a custom DRF permission class for an exact set of roles."""

    class DynamicRolePermission(RolePermission):
        allowed_roles = tuple(roles)

    return DynamicRolePermission
