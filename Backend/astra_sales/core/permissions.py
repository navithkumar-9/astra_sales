from rest_framework import permissions
from core.models.user import RoleChoices, AccessLevelChoices


def is_edit_enabled(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and getattr(user, 'access_level', None) != AccessLevelChoices.VIEW
    )


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow Superadmins or Admins with EDIT access to edit/delete master data,
    but allow authenticated users to view it.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)

        return is_edit_enabled(request.user) and request.user.role in (
            RoleChoices.SUPERADMIN,
            RoleChoices.ADMIN,
        )


class CanEditEnquiry(permissions.BasePermission):
    """
    Custom permission for Enquiry editing and creation.
    Users with VIEW access level are strictly read-only.
    Users with EDIT access level:
      - SUPERADMIN, ADMIN, RFQ_TRACKER can edit any enquiry.
      - SALES_REP can only edit enquiries assigned to them.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)

        return is_edit_enabled(request.user) and request.user.role in (
            RoleChoices.SUPERADMIN,
            RoleChoices.ADMIN,
            RoleChoices.RFQ_TRACKER,
            RoleChoices.SALES_REP,
        )

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        if not is_edit_enabled(request.user):
            return False

        if request.user.role in (RoleChoices.SUPERADMIN, RoleChoices.ADMIN, RoleChoices.RFQ_TRACKER):
            return True

        if request.user.role == RoleChoices.SALES_REP:
            return obj.sales_rep_id == request.user.id

        return False


class IsActivityOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission for Activity.
    Users with VIEW access cannot modify activities.
    Admins and Superadmins can edit/delete any non-SYSTEM activity.
    Users can only edit/delete their own activities.
    SYSTEM activities cannot be modified by anyone.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return is_edit_enabled(request.user)

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        if not is_edit_enabled(request.user):
            return False

        if obj.activity_type == 'SYSTEM':
            return False

        if request.user.role in (RoleChoices.SUPERADMIN, RoleChoices.ADMIN):
            return True

        return obj.user_id == request.user.id

