from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from django.core.exceptions import PermissionDenied
from core.models.user import User, RoleChoices
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.fg import FG
from core.models.rfq import RFQ
from core.models.enquiry import Enquiry
from core.services.user_service import UserService, UserHasEnquiriesError


class UserDeletionTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Users
        self.superadmin = User.objects.create_superuser(
            username="superadmin_test",
            password="password123",
            role=RoleChoices.SUPERADMIN,
            name="Super Admin"
        )
        self.admin = User.objects.create_user(
            username="admin_test",
            password="password123",
            role=RoleChoices.ADMIN,
            name="Admin User"
        )
        self.sales_rep_1 = User.objects.create_user(
            username="sales_rep_1",
            password="password123",
            role=RoleChoices.SALES_REP,
            name="Sales Rep 1"
        )
        self.sales_rep_2 = User.objects.create_user(
            username="sales_rep_2",
            password="password123",
            role=RoleChoices.SALES_REP,
            name="Sales Rep 2"
        )
        self.rfq_tracker = User.objects.create_user(
            username="rfq_tracker_test",
            password="password123",
            role=RoleChoices.RFQ_TRACKER,
            name="RFQ Tracker"
        )

        # Master Data for Enquiry
        self.customer = Customer.objects.create(name="Customer Test")
        self.sbu = SBU.objects.create(name="SBU Test")
        self.division = Division.objects.create(name="Division Test")
        self.rfq = RFQ.objects.create(name="RFQ Test")
        self.fg = FG.objects.create(fg_type="FG Test")

        # Enquiry assigned to sales_rep_1
        self.enquiry = Enquiry.objects.create(
            project_number="P-TEST-001",
            rfq_date="2026-07-01",
            rfq_no="RFQ-001",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Test Project",
            division=self.division,
            rfq_due_date="2026-07-10",
            rfq_due_time="10:00:00",
            rfq_assign_date="2026-07-02",
            rfq_type=self.rfq,
            fg_type=self.fg,
            sales_rep=self.sales_rep_1,
            status="Pending with Engg"
        )

    def test_delete_user_without_enquiries_succeeds(self):
        """Deleting a user with no assigned enquiries succeeds normally."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(f"/api/users/{self.sales_rep_2.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(User.objects.filter(id=self.sales_rep_2.id).exists())

    def test_delete_user_with_enquiries_returns_409_conflict(self):
        """Deleting a user referenced by Enquiry.sales_rep returns 409 Conflict with structured metadata."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(f"/api/users/{self.sales_rep_1.id}/")
        self.assertEqual(response.status_code, 409)

        data = response.json()
        self.assertFalse(data["success"])
        self.assertIn("assigned as sales rep", data["message"])
        self.assertEqual(data["errors"]["action_required"], "reassign_or_deactivate")
        self.assertEqual(data["errors"]["enquiry_count"], 1)
        self.assertEqual(data["errors"]["user_id"], self.sales_rep_1.id)

        # Verify user was NOT deleted
        self.assertTrue(User.objects.filter(id=self.sales_rep_1.id).exists())

    def test_reassign_and_delete_user_succeeds(self):
        """Passing reassign_to transfers enquiries and deletes the user."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(
            f"/api/users/{self.sales_rep_1.id}/?reassign_to={self.sales_rep_2.id}"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Enquiries reassigned to sales_rep_2
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.sales_rep_id, self.sales_rep_2.id)

        # sales_rep_1 is now deleted
        self.assertFalse(User.objects.filter(id=self.sales_rep_1.id).exists())

    def test_reassign_to_self_fails(self):
        """Cannot reassign enquiries to the same user being deleted."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(
            f"/api/users/{self.sales_rep_1.id}/?reassign_to={self.sales_rep_1.id}"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.filter(id=self.sales_rep_1.id).exists())

    def test_reassign_to_inactive_user_fails(self):
        """Cannot reassign enquiries to an inactive user."""
        self.sales_rep_2.is_active = False
        self.sales_rep_2.save()

        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(
            f"/api/users/{self.sales_rep_1.id}/?reassign_to={self.sales_rep_2.id}"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.filter(id=self.sales_rep_1.id).exists())

    def test_deactivate_user_via_delete_endpoint(self):
        """Passing deactivate=true soft-deletes the user without deleting records."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(
            f"/api/users/{self.sales_rep_1.id}/?deactivate=true"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.sales_rep_1.refresh_from_db()
        self.assertFalse(self.sales_rep_1.is_active)

        # Enquiry still points to sales_rep_1
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.sales_rep_id, self.sales_rep_1.id)

    def test_sales_rep_cannot_delete_users(self):
        """SALES_REP has no permission to delete users."""
        self.client.force_authenticate(user=self.sales_rep_1)
        response = self.client.delete(f"/api/users/{self.sales_rep_2.id}/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("do not have permission", response.json()["message"])

    def test_rfq_tracker_cannot_delete_users(self):
        """RFQ_TRACKER has no permission to delete users."""
        self.client.force_authenticate(user=self.rfq_tracker)
        response = self.client.delete(f"/api/users/{self.sales_rep_2.id}/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("do not have permission", response.json()["message"])

    def test_admin_cannot_delete_superadmin(self):
        """ADMIN cannot delete a SUPERADMIN."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(f"/api/users/{self.superadmin.id}/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Admin cannot delete Superadmin", response.json()["message"])

    def test_cannot_delete_oneself(self):
        """User cannot delete their own account."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(f"/api/users/{self.admin.id}/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("cannot delete yourself", response.json()["message"])
