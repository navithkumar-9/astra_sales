from django.core.exceptions import PermissionDenied

from core.models.user import RoleChoices, AccessLevelChoices


class UserAuthorizationPolicy:
    manageable_roles_by_creator = {
        RoleChoices.SUPERADMIN: (
            RoleChoices.ADMIN,
            RoleChoices.RFQ_TRACKER,
            RoleChoices.SALES_REP,
        ),
        RoleChoices.ADMIN: (
            RoleChoices.ADMIN,
            RoleChoices.RFQ_TRACKER,
            RoleChoices.SALES_REP,
        ),
    }

    def assert_can_create(self, creator, role):
        if getattr(creator, "access_level", None) == AccessLevelChoices.VIEW:
            raise PermissionDenied("Users with view-only access cannot create users.")

        allowed_roles = self.manageable_roles_by_creator.get(creator.role)
        if not allowed_roles:
            raise PermissionDenied("You do not have permission to create users.")

        if role not in allowed_roles:
            allowed_label = " or ".join(role.label for role in allowed_roles)
            raise PermissionDenied(f"{creator.role.title()} can only create {allowed_label}.")

    def assert_can_list(self, requestor):
        if requestor.role not in (
            RoleChoices.SUPERADMIN,
            RoleChoices.ADMIN,
            RoleChoices.RFQ_TRACKER,
            RoleChoices.SALES_REP,
        ):
            raise PermissionDenied("You do not have permission to list users.")

    def assert_can_update(self, requestor, target_user, data):
        if getattr(requestor, "access_level", None) == AccessLevelChoices.VIEW:
            raise PermissionDenied("Users with view-only access cannot update users.")

        if data.get("is_active") is False and requestor.pk == target_user.pk:
            raise ValueError("You cannot deactivate yourself.")

        if "access_level" in data and requestor.role != RoleChoices.SUPERADMIN:
            raise PermissionDenied("Only Superadmin can change user access level.")

        if requestor.role == RoleChoices.SUPERADMIN:
            if target_user.role == RoleChoices.SUPERADMIN and requestor.pk != target_user.pk:
                raise PermissionDenied("You cannot update another Superadmin.")
            return

        if requestor.role == RoleChoices.ADMIN:
            self._assert_admin_can_update(requestor, target_user, data)
            return

        raise PermissionDenied("You do not have permission to update users.")

    def assert_can_delete(self, requestor, target_user):
        if getattr(requestor, "access_level", None) == AccessLevelChoices.VIEW:
            raise PermissionDenied("Users with view-only access cannot delete users.")

        if requestor.pk == target_user.pk:
            raise ValueError("You cannot delete yourself.")

        if requestor.role == RoleChoices.SUPERADMIN:
            return

        if requestor.role == RoleChoices.ADMIN:
            if target_user.role != RoleChoices.SUPERADMIN:
                return
            raise PermissionDenied("Admin cannot delete Superadmin.")

        raise PermissionDenied("You do not have permission to delete users.")

    def assert_can_reassign(self, requestor, source_user, target_user):
        """Verify requestor can reassign enquiries from source_user to target_user."""
        self.assert_can_delete(requestor, source_user)

        if source_user.pk == target_user.pk:
            raise ValueError("Cannot reassign enquiries to the same user.")

        if not target_user.is_active:
            raise ValueError("Cannot reassign enquiries to an inactive user.")

    def _assert_admin_can_update(self, requestor, target_user, data):
        requested_role = data.get("role")

        if target_user.pk == requestor.pk:
            if requested_role == RoleChoices.SUPERADMIN:
                raise PermissionDenied("You cannot elevate yourself to Superadmin.")
            return

        if target_user.role == RoleChoices.SUPERADMIN:
            raise PermissionDenied("Admin cannot modify Superadmin.")

        if requested_role == RoleChoices.SUPERADMIN:
            raise PermissionDenied("You cannot elevate users to Superadmin.")

