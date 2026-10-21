from django.test import TestCase
from django.core.exceptions import PermissionDenied
from rest_framework.test import APIClient
from rest_framework import status

from core.models.user import User, RoleChoices, AccessLevelChoices
from core.models.enquiry import Enquiry
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.rfq import RFQ
from core.models.fg import FG
from core.services.user_service import UserService


class AccessLevelTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.superadmin = User.objects.create_superuser(
            username="superadmin_test",
            password="password123",
            role=RoleChoices.SUPERADMIN,
            access_level=AccessLevelChoices.EDIT,
        )
        self.admin = User.objects.create_user(
            username="admin_test",
            password="password123",
            role=RoleChoices.ADMIN,
            access_level=AccessLevelChoices.EDIT,
        )
        self.customer = Customer.objects.create(name="Test Customer")
        self.sbu = SBU.objects.create(name="Test SBU")
        self.division = Division.objects.create(name="Test Division")
        self.rfq = RFQ.objects.create(name="Test RFQ")
        self.fg = FG.objects.create(fg_type="Test FG")


    def test_sales_rep_default_access_level_is_view(self):
        """Newly created Sales Reps must default to VIEW access level."""
        sales_rep = UserService.create_user(
            creator=self.superadmin,
            username="rep_default_view",
            password="password123",
            role=RoleChoices.SALES_REP,
        )
        self.assertEqual(sales_rep.access_level, AccessLevelChoices.VIEW)
        self.assertFalse(sales_rep.can_edit)

    def test_admin_default_access_level_is_edit(self):
        """Newly created Admins and RFQ Trackers must default to EDIT access level."""
        admin_user = UserService.create_user(
            creator=self.superadmin,
            username="new_admin",
            password="password123",
            role=RoleChoices.ADMIN,
        )
        self.assertEqual(admin_user.access_level, AccessLevelChoices.EDIT)
        self.assertTrue(admin_user.can_edit)

        rfq_tracker = UserService.create_user(
            creator=self.superadmin,
            username="new_rfq",
            password="password123",
            role=RoleChoices.RFQ_TRACKER,
        )
        self.assertEqual(rfq_tracker.access_level, AccessLevelChoices.EDIT)
        self.assertTrue(rfq_tracker.can_edit)

    def test_superadmin_can_create_sales_rep_with_edit_access(self):
        """Superadmin can explicitly grant EDIT access when creating a Sales Rep."""
        sales_rep = UserService.create_user(
            creator=self.superadmin,
            username="rep_with_edit",
            password="password123",
            role=RoleChoices.SALES_REP,
            access_level=AccessLevelChoices.EDIT,
        )
        self.assertEqual(sales_rep.access_level, AccessLevelChoices.EDIT)
        self.assertTrue(sales_rep.can_edit)

    def test_superadmin_can_toggle_access_level(self):
        """Superadmin can update user access_level from VIEW to EDIT and vice versa."""
        rep = UserService.create_user(
            creator=self.superadmin,
            username="rep_toggle",
            password="password123",
            role=RoleChoices.SALES_REP,
        )
        self.assertEqual(rep.access_level, AccessLevelChoices.VIEW)

        # Grant EDIT access
        updated = UserService.update_user(
            requestor=self.superadmin,
            user_id=rep.id,
            data={"access_level": AccessLevelChoices.EDIT},
        )
        self.assertEqual(updated.access_level, AccessLevelChoices.EDIT)
        self.assertTrue(updated.can_edit)

        # Revert to VIEW access
        updated2 = UserService.update_user(
            requestor=self.superadmin,
            user_id=rep.id,
            data={"access_level": AccessLevelChoices.VIEW},
        )
        self.assertEqual(updated2.access_level, AccessLevelChoices.VIEW)
        self.assertFalse(updated2.can_edit)

    def test_non_superadmin_cannot_change_access_level(self):
        """Admin without superadmin authority cannot change access_level."""
        rep = UserService.create_user(
            creator=self.superadmin,
            username="rep_protected",
            password="password123",
            role=RoleChoices.SALES_REP,
        )
        with self.assertRaises(PermissionDenied):
            UserService.update_user(
                requestor=self.admin,
                user_id=rep.id,
                data={"access_level": AccessLevelChoices.EDIT},
            )

    def test_view_only_user_cannot_create_or_update_users(self):
        """Users with VIEW access level cannot create or update users."""
        view_admin = User.objects.create_user(
            username="view_admin",
            password="password123",
            role=RoleChoices.ADMIN,
            access_level=AccessLevelChoices.VIEW,
        )
        with self.assertRaises(PermissionDenied):
            UserService.create_user(
                creator=view_admin,
                username="fail_create",
                password="password123",
                role=RoleChoices.SALES_REP,
            )

        with self.assertRaises(PermissionDenied):
            UserService.update_user(
                requestor=view_admin,
                user_id=self.admin.id,
                data={"name": "New Name"},
            )

    def test_view_only_sales_rep_cannot_mutate_enquiry(self):
        """Sales Rep with VIEW access level cannot create, update, or delete enquiries."""
        from django.utils import timezone
        rep = UserService.create_user(
            creator=self.superadmin,
            username="rep_view_enq",
            password="password123",
            role=RoleChoices.SALES_REP,
            access_level=AccessLevelChoices.VIEW,
        )
        enquiry = Enquiry.objects.create(
            project_number="PRJ-TEST-VIEW",
            rfq_date=timezone.now().date(),
            rfq_no="RFQ-V1",
            customer=self.customer,
            sbu=self.sbu,
            project_name="View Only Project",
            division=self.division,
            rfq_due_date=timezone.now().date(),
            rfq_due_time="12:00:00",
            rfq_assign_date=timezone.now().date(),
            rfq_type=self.rfq,
            fg_type=self.fg,
            sales_rep=rep,
            status="Pending with Engg",
        )

        self.client.force_authenticate(user=rep)

        # Attempt to create enquiry -> 403 Forbidden
        post_res = self.client.post("/api/enquiries/", {
            "customer": self.customer.id,
            "project_name": "Forbidden Project",
            "rfq_date": str(timezone.now().date()),
            "rfq_due_date": str(timezone.now().date()),
            "rfq_due_time": "12:00:00",
            "rfq_assign_date": str(timezone.now().date()),
            "sbu": self.sbu.id,
            "division": self.division.id,
            "rfq_type": self.rfq.id,
            "fg_type": self.fg.id,
            "rfq_no": "FORBIDDEN-RFQ",
        })
        self.assertEqual(post_res.status_code, status.HTTP_403_FORBIDDEN)

        # Attempt to update enquiry -> 403 Forbidden
        put_res = self.client.put(f"/api/enquiries/{enquiry.id}/", {
            "engg_remarks": "Trying to edit",
        })
        self.assertEqual(put_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_edit_sales_rep_can_update_assigned_enquiry(self):
        """Sales Rep with EDIT access level can update assigned enquiry."""
        from django.utils import timezone
        rep = UserService.create_user(
            creator=self.superadmin,
            username="rep_edit_enq",
            password="password123",
            role=RoleChoices.SALES_REP,
            access_level=AccessLevelChoices.EDIT,
        )
        enquiry = Enquiry.objects.create(
            project_number="PRJ-TEST-EDIT",
            rfq_date=timezone.now().date(),
            rfq_no="RFQ-E1",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Edit Project",
            division=self.division,
            rfq_due_date=timezone.now().date(),
            rfq_due_time="12:00:00",
            rfq_assign_date=timezone.now().date(),
            rfq_type=self.rfq,
            fg_type=self.fg,
            sales_rep=rep,
            status="Pending with Engg",
        )

        self.client.force_authenticate(user=rep)
        put_res = self.client.patch(f"/api/enquiries/{enquiry.id}/", {
            "engg_remarks": "Updated by edit sales rep",
        })
        self.assertEqual(put_res.status_code, status.HTTP_200_OK)
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.engg_remarks, "Updated by edit sales rep")




    def test_user_detail_get_endpoint(self):
        """GET /api/users/<pk>/ retrieves user with access_level."""
        self.client.force_authenticate(user=self.superadmin)
        res = self.client.get(f"/api/users/{self.admin.id}/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertEqual(data["username"], "admin_test")
        self.assertEqual(data["access_level"], AccessLevelChoices.EDIT)

    def test_edit_user_same_username_succeeds(self):
        """PUT /api/users/<pk>/ with current username must succeed without duplicate error."""
        self.client.force_authenticate(user=self.superadmin)
        res = self.client.put(
            f"/api/users/{self.admin.id}/",
            {
                "username": self.admin.username,
                "name": "Updated Admin Name",
                "role": RoleChoices.ADMIN,
                "access_level": AccessLevelChoices.EDIT,
                "is_active": True,
            },
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.json()["success"])
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.name, "Updated Admin Name")

    def test_edit_user_duplicate_username_fails(self):
        """PUT /api/users/<pk>/ with an existing another user's username must fail with 400."""
        self.client.force_authenticate(user=self.superadmin)
        res = self.client.put(
            f"/api/users/{self.admin.id}/",
            {
                "username": self.superadmin.username,
                "name": "Duplicate Username Attempt",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(res.json()["success"])
        self.assertIn("username", res.json()["errors"])

    def test_edit_user_patch_succeeds(self):
        """PATCH /api/users/<pk>/ updates partial user fields successfully."""
        self.client.force_authenticate(user=self.superadmin)
        res = self.client.patch(
            f"/api/users/{self.admin.id}/",
            {
                "name": "Partially Patched Admin",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.name, "Partially Patched Admin")
