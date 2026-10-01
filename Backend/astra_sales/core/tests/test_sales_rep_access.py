from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from core.models.user import User, RoleChoices
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.fg import FG
from core.models.rfq import RFQ
from core.models.enquiry import Enquiry
from core.services.cache_service import CacheService


class SalesRepAccessTestCase(TestCase):
    def setUp(self):
        CacheService.invalidate_all_enquiries()
        self.client = APIClient()

        # Users
        self.admin = User.objects.create_user(
            username="admin_test",
            password="password123",
            role=RoleChoices.ADMIN,
            name="Admin"
        )
        self.rfq_tracker = User.objects.create_user(
            username="tracker_test",
            password="password123",
            role=RoleChoices.RFQ_TRACKER,
            name="RFQ Tracker"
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

        # Master Data
        self.customer = Customer.objects.create(name="Customer Corp")
        self.sbu = SBU.objects.create(name="SBU Solar")
        self.division = Division.objects.create(name="Division PV")
        self.rfq = RFQ.objects.create(name="RFQ Custom")
        self.fg = FG.objects.create(fg_type="Module FG")

        # Enquiry 1 assigned to Sales Rep 1
        self.enquiry_1 = Enquiry.objects.create(
            project_number="P-REP1-001",
            rfq_date="2026-07-01",
            rfq_no="RFQ-REP1",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Rep 1 Project",
            division=self.division,
            rfq_due_date="2026-07-15",
            rfq_due_time="14:00:00",
            rfq_assign_date="2026-07-02",
            rfq_type=self.rfq,
            fg_type=self.fg,
            sales_rep=self.sales_rep_1,
            status="Pending with Engg"
        )

        # Enquiry 2 assigned to Sales Rep 2
        self.enquiry_2 = Enquiry.objects.create(
            project_number="P-REP2-002",
            rfq_date="2026-07-02",
            rfq_no="RFQ-REP2",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Rep 2 Project",
            division=self.division,
            rfq_due_date="2026-07-16",
            rfq_due_time="15:00:00",
            rfq_assign_date="2026-07-03",
            rfq_type=self.rfq,
            fg_type=self.fg,
            sales_rep=self.sales_rep_2,
            status="Pending with Engg"
        )

    def test_sales_rep_sees_only_own_enquiries(self):
        """SALES_REP list query returns only their own assigned enquiries."""
        self.client.force_authenticate(user=self.sales_rep_1)
        response = self.client.get("/api/enquiries/?all_years=true")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()
        results = data.get("results", data.get("data", {}).get("results", []))
        project_numbers = [item["project_number"] for item in results]

        self.assertIn("P-REP1-001", project_numbers)
        self.assertNotIn("P-REP2-002", project_numbers)

    def test_admin_sees_all_enquiries(self):
        """ADMIN sees enquiries assigned to all sales reps."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.get("/api/enquiries/?all_years=true")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()
        results = data.get("results", data.get("data", {}).get("results", []))
        project_numbers = [item["project_number"] for item in results]

        self.assertIn("P-REP1-001", project_numbers)
        self.assertIn("P-REP2-002", project_numbers)

    def test_rfq_tracker_sees_all_enquiries(self):
        """RFQ_TRACKER sees enquiries assigned to all sales reps."""
        self.client.force_authenticate(user=self.rfq_tracker)
        response = self.client.get("/api/enquiries/?all_years=true")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()
        results = data.get("results", data.get("data", {}).get("results", []))
        project_numbers = [item["project_number"] for item in results]

        self.assertIn("P-REP1-001", project_numbers)
        self.assertIn("P-REP2-002", project_numbers)

    def test_sales_rep_can_edit_own_enquiry(self):
        """SALES_REP can update their assigned enquiry."""
        self.client.force_authenticate(user=self.sales_rep_1)
        response = self.client.patch(
            f"/api/enquiries/{self.enquiry_1.id}/",
            {"project_name": "Updated by Rep 1"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.enquiry_1.refresh_from_db()
        self.assertEqual(self.enquiry_1.project_name, "Updated by Rep 1")

    def test_sales_rep_cannot_edit_other_rep_enquiry(self):
        """SALES_REP cannot update an enquiry assigned to another sales rep."""
        self.client.force_authenticate(user=self.sales_rep_1)
        response = self.client.patch(
            f"/api/enquiries/{self.enquiry_2.id}/",
            {"project_name": "Hacked by Rep 1"}
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_rfq_tracker_can_edit_any_enquiry(self):
        """RFQ_TRACKER can update any enquiry."""
        self.client.force_authenticate(user=self.rfq_tracker)
        response = self.client.patch(
            f"/api/enquiries/{self.enquiry_1.id}/",
            {"project_name": "Updated by Tracker"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.enquiry_1.refresh_from_db()
        self.assertEqual(self.enquiry_1.project_name, "Updated by Tracker")

    def test_sales_rep_can_view_performance_report(self):
        """SALES_REP can view the sales rep performance report endpoint."""
        self.client.force_authenticate(user=self.sales_rep_1)
        response = self.client.get("/api/dashboard/sales-rep-performance/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.json()["success"])

    def test_sales_rep_can_trigger_mail_all(self):
        """SALES_REP has permission to trigger the pipeline mail report."""
        self.client.force_authenticate(user=self.sales_rep_1)
        response = self.client.post("/api/mails/mail-all/")
        # Should be 202 ACCEPTED or 429 if cooldown active
        self.assertIn(response.status_code, [status.HTTP_202_ACCEPTED, status.HTTP_429_TOO_MANY_REQUESTS])

    def test_enquiry_cache_isolation_between_roles(self):
        """Cache keys differ per sales rep and global roles so data does not leak."""
        # Rep 1 query
        self.client.force_authenticate(user=self.sales_rep_1)
        res1 = self.client.get("/api/enquiries/?all_years=true")
        self.assertEqual(res1.status_code, 200)

        # Rep 2 query with exact same params
        self.client.force_authenticate(user=self.sales_rep_2)
        res2 = self.client.get("/api/enquiries/?all_years=true")
        self.assertEqual(res2.status_code, 200)

        # Rep 2 must see Rep 2's enquiry, not Rep 1's cached results
        results2 = res2.json().get("results", res2.json().get("data", {}).get("results", []))
        p_nums = [item["project_number"] for item in results2]
        self.assertIn("P-REP2-002", p_nums)
        self.assertNotIn("P-REP1-001", p_nums)
