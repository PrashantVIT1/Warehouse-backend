
from rest_framework.permissions import BasePermission

from .models import UserRole


def user_has_rbac_permission(user, permission_name):
    """
    Return True if the authenticated user has the requested RBAC permission
    through any assigned role.
    """
    if not user or not user.is_authenticated:
        return False

    return UserRole.objects.filter(
        user=user,
        role__permission_assignments__permission__name=permission_name,
    ).exists()


class HasRBACPermission(BasePermission):
    """
    Checks permissions against the application's RBAC database.

    Supported view configuration:

    1. Single permission:
       rbac_permission = "warehouse_map_view"

    2. Per-method/action permissions:
       rbac_permissions = {
           "GET": "warehouse_map_view",
           "POST": "pallet_load",
       }

       ViewSet action names can also be used:
       rbac_permissions = {
           "list": "warehouse_map_view",
           "retrieve": "pallet_details_view",
           "load": "pallet_load",
       }
    """

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        # Per-action / per-method permission configuration
        permission_map = getattr(view, "rbac_permissions", None)

        if permission_map is not None:
            action = getattr(view, "action", None)
            method = request.method.upper()

            permission_name = None

            # Prefer ViewSet action name
            if action and action in permission_map:
                permission_name = permission_map[action]

            # Otherwise use HTTP method
            elif method in permission_map:
                permission_name = permission_map[method]

            # Unmapped methods/actions are denied
            if not permission_name:
                return False

            return user_has_rbac_permission(user, permission_name)

        # Single permission configuration
        permission_name = getattr(view, "rbac_permission", None)

        if not permission_name:
            return False

        return user_has_rbac_permission(user, permission_name)


class HasAdminRole(BasePermission):
    """
    Requires the authenticated user to have the Admin role assigned.

    Used for administrative endpoints that are not covered by a named
    RBAC permission (e.g. listing users).
    """

    message = "Admin role required."

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        return user.rbac_roles.filter(role__name="Admin").exists()
