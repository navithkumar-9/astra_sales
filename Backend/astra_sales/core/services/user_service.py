from django.db import transaction
from django.db.models import ProtectedError

from core.models.user import User, RoleChoices, AccessLevelChoices
from core.models.enquiry import Enquiry
from core.metrics import record_user_operation
from core.policies import UserAuthorizationPolicy
from core.services.enquiry_service import refresh_enquiry_caches_after_commit


class UserHasEnquiriesError(Exception):
    """Raised when attempting to delete a user who has assigned enquiries."""

    def __init__(self, user, enquiry_count):
        self.user = user
        self.enquiry_count = enquiry_count
        super().__init__(
            f"Cannot delete user '{user.username}'. "
            f"They are assigned as sales rep on {enquiry_count} enquiries."
        )


class UserService:
    policy = UserAuthorizationPolicy()

    @classmethod
    def create_user(cls, creator, username, password, role, name="", access_level=None):
        try:
            cls.policy.assert_can_create(creator, role)
            cls._assert_username_available(username)

            if not access_level:
                if role == RoleChoices.SALES_REP:
                    access_level = AccessLevelChoices.VIEW
                else:
                    access_level = AccessLevelChoices.EDIT

            user = User.objects.create_user(
                username=username,
                password=password,
                role=role,
                name=name,
                access_level=access_level,
            )
            record_user_operation("create", True)
            refresh_enquiry_caches_after_commit()
            return user
        except Exception:
            record_user_operation("create", False)
            raise


    @classmethod
    def list_users(
        cls, requestor, search=None, role=None, is_active=None, ordering=None
    ):
        cls.policy.assert_can_list(requestor)

        if requestor.role not in (RoleChoices.SUPERADMIN, RoleChoices.ADMIN):
            role = RoleChoices.SALES_REP

        if requestor.role == RoleChoices.SUPERADMIN:
            queryset = User.objects.all().order_by("-date_joined")
        elif requestor.role == RoleChoices.ADMIN:
            queryset = User.objects.exclude(role=RoleChoices.SUPERADMIN).order_by(
                "-date_joined"
            )
        else:
            queryset = User.objects.filter(role=RoleChoices.SALES_REP).order_by(
                "-date_joined"
            )

        if search:
            from django.db.models import Q

            queryset = queryset.filter(
                Q(username__icontains=search) | Q(name__icontains=search)
            )

        if role:
            queryset = queryset.filter(role=role)

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active)

        allowed_ordering_fields = {
            "username",
            "name",
            "role",
            "is_active",
            "date_joined",
        }
        if ordering:
            direction = "-" if ordering.startswith("-") else ""
            field = ordering[1:] if direction else ordering
            if field in allowed_ordering_fields:
                queryset = queryset.order_by(f"{direction}{field}")

        return queryset

    @classmethod
    def update_user(cls, requestor, user_id, data):
        try:
            target_user = cls._get_user(user_id)
            cls.policy.assert_can_update(requestor, target_user, data)
            cls._apply_updates(target_user, data)
            target_user.save()
            record_user_operation("update", True)
            refresh_enquiry_caches_after_commit()
            return target_user
        except Exception:
            record_user_operation("update", False)
            raise

    @classmethod
    def delete_user(cls, requestor, user_id):
        try:
            target_user = cls._get_user(user_id)
            cls.policy.assert_can_delete(requestor, target_user)
            try:
                target_user.delete()
            except ProtectedError:
                enquiry_count = Enquiry.objects.filter(sales_rep=target_user).count()
                raise UserHasEnquiriesError(
                    user=target_user,
                    enquiry_count=enquiry_count,
                )
            record_user_operation("delete", True)
            refresh_enquiry_caches_after_commit()
            return True
        except UserHasEnquiriesError:
            raise
        except Exception:
            record_user_operation("delete", False)
            raise

    @classmethod
    @transaction.atomic
    def reassign_and_delete_user(cls, requestor, user_id, reassign_to_id):
        """Reassign all enquiries from one user to another, then delete the original user."""
        try:
            target_user = cls._get_user(user_id)
            reassign_to = cls._get_user(reassign_to_id)
            cls.policy.assert_can_reassign(requestor, target_user, reassign_to)

            reassigned_count = Enquiry.objects.filter(
                sales_rep=target_user
            ).update(sales_rep=reassign_to)

            target_user.delete()
            record_user_operation("delete", True)
            refresh_enquiry_caches_after_commit()
            return reassigned_count
        except Exception:
            record_user_operation("delete", False)
            raise

    @classmethod
    def deactivate_user(cls, requestor, user_id):
        """Deactivate a user instead of deleting when they have assigned enquiries."""
        try:
            target_user = cls._get_user(user_id)
            cls.policy.assert_can_delete(requestor, target_user)
            target_user.is_active = False
            target_user.save(update_fields=["is_active"])
            record_user_operation("deactivate", True)
            refresh_enquiry_caches_after_commit()
            return target_user
        except Exception:
            record_user_operation("deactivate", False)
            raise

    @classmethod
    def get_user(cls, requestor, user_id):
        cls.policy.assert_can_list(requestor)
        target_user = cls._get_user(user_id)
        if requestor.role not in (RoleChoices.SUPERADMIN, RoleChoices.ADMIN):
            if target_user.pk != requestor.pk and target_user.role != RoleChoices.SALES_REP:
                from django.core.exceptions import PermissionDenied
                raise PermissionDenied("You do not have permission to view this user.")
        elif requestor.role == RoleChoices.ADMIN and target_user.role == RoleChoices.SUPERADMIN:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied("Admin cannot view Superadmin details.")
        return target_user

    @staticmethod
    def _get_user(user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            raise ValueError("User does not exist.")

    @staticmethod
    def _assert_username_available(username, user_id=None):
        query = User.objects.filter(username=username)
        if user_id is not None:
            query = query.exclude(pk=user_id)
        if query.exists():
            raise ValueError("User with this username already exists.")

    @classmethod
    def _apply_updates(cls, target_user, data):
        if "username" in data:
            cls._assert_username_available(data["username"], target_user.pk)
            target_user.username = data["username"]

        if "name" in data:
            target_user.name = data["name"]

        if "role" in data:
            target_user.role = data["role"]

        if "access_level" in data:
            target_user.access_level = data["access_level"]

        if "is_active" in data:
            target_user.is_active = data["is_active"]

        if data.get("password"):
            target_user.set_password(data["password"])

