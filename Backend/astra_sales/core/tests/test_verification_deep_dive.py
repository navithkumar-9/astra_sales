import json
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone
from django.core.cache import cache
from rest_framework.test import APITestCase
from rest_framework import status

from core.models.user import User, RoleChoices, AccessLevelChoices
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.rfq import RFQ
from core.models.fg import FG
from core.models.enquiry import Enquiry, EnquiryFGDetail
from core.services.workflow_engine import WorkflowEngine
from core.services.dashboard_service import DashboardService
from core.services.cache_service import CacheService
from core.services.financial_year_service import FinancialYearService


class ComprehensiveBackendVerificationTest(APITestCase):

    def setUp(self):
        cache.clear()
        self.today = timezone.now().date()
        self.yesterday = self.today - timedelta(days=1)
        self.tomorrow = self.today + timedelta(days=1)

        self.superadmin = User.objects.create_user(
            username="superadmin_test", role=RoleChoices.SUPERADMIN, access_level=AccessLevelChoices.EDIT, password="Password123!"
        )
        self.admin = User.objects.create_user(
            username="admin_test", role=RoleChoices.ADMIN, access_level=AccessLevelChoices.EDIT, password="Password123!"
        )
        self.admin_view_only = User.objects.create_user(
            username="admin_vo_test", role=RoleChoices.ADMIN, access_level=AccessLevelChoices.VIEW, password="Password123!"
        )
        self.rfq_tracker = User.objects.create_user(
            username="tracker_test", role=RoleChoices.RFQ_TRACKER, access_level=AccessLevelChoices.EDIT, password="Password123!"
        )
        self.sales_rep1 = User.objects.create_user(
            username="rep1_test", name="Alice Rep", role=RoleChoices.SALES_REP, access_level=AccessLevelChoices.EDIT, password="Password123!"
        )
        self.sales_rep2 = User.objects.create_user(
            username="rep2_test", name="Bob Rep", role=RoleChoices.SALES_REP, access_level=AccessLevelChoices.EDIT, password="Password123!"
        )
        self.sales_rep_view_only = User.objects.create_user(
            username="rep_vo_test", name="Charlie Rep", role=RoleChoices.SALES_REP, access_level=AccessLevelChoices.VIEW, password="Password123!"
        )

        self.customer_a = Customer.objects.create(name="Customer Alpha")
        self.customer_b = Customer.objects.create(name="Customer Beta")
        self.sbu = SBU.objects.create(name="Aerospace SBU")
        self.division = Division.objects.create(name="Defense Division")
        self.rfq_firm = RFQ.objects.create(name="Firm RFQ")
        self.rfq_budget = RFQ.objects.create(name="Budgetary RFQ")
        self.fg = FG.objects.create(fg_type="Machined Parts")


    def test_enquiry_auto_advancement_pipeline(self):
        self.client.force_authenticate(user=self.admin)

        payload = {
            "rfq_no": "RFQ-WF-001",
            "project_name": "Project Workflow 1",
            "customer": self.customer_a.id,
            "sbu": self.sbu.id,
            "division": self.division.id,
            "rfq_type": self.rfq_firm.id,
            "fg_type": self.fg.id,
            "sales_rep": self.sales_rep1.id,
            "rfq_date": str(self.today),
            "rfq_due_date": str(self.tomorrow),
            "rfq_due_time": "17:00:00",
            "rfq_assign_date": str(self.today),
            "fg_details": [{"fg_part_no": "PART-001", "qty": 10, "transcon_value": 5000.00}],
        }
        res = self.client.post("/api/enquiries/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)
        item_data = res.data.get("data", res.data)
        enq_id = item_data["id"]
        self.assertEqual(item_data["status"], "Pending with Engg")

        res = self.client.patch(f"/api/enquiries/{enq_id}/", {"actual_date_of_engg": str(self.today)}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        item_data = res.data.get("data", res.data)
        self.assertEqual(item_data["status"], "Pending with Costing")

        res = self.client.patch(f"/api/enquiries/{enq_id}/", {"actual_date_of_costing": str(self.today)}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        item_data = res.data.get("data", res.data)
        self.assertEqual(item_data["status"], "Pending with Sales")

        res = self.client.patch(f"/api/enquiries/{enq_id}/", {"actual_date_of_sales": str(self.today)}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        item_data = res.data.get("data", res.data)
        self.assertEqual(item_data["status"], "Sales to Quote")

        res = self.client.patch(f"/api/enquiries/{enq_id}/", {"quote_value": 75000.00, "quote_date": str(self.today)}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        item_data = res.data.get("data", res.data)
        self.assertEqual(item_data["status"], "Quote Submitted")

        res = self.client.patch(f"/api/enquiries/{enq_id}/", {"status": "Won", "po_value": 72000.00, "po_no": "PO-WF-001"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        item_data = res.data.get("data", res.data)
        self.assertEqual(item_data["status"], "Won")

    def test_sales_rep_cannot_skip_pipeline_stages(self):
        enq = Enquiry.objects.create(
            project_number="TISPL-SKIP-1", rfq_date=self.today, rfq_due_date=self.tomorrow, rfq_due_time="17:00:00",
            rfq_assign_date=self.today, rfq_no="RFQ-SKIP-1", customer=self.customer_a, sbu=self.sbu,
            division=self.division, rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.sales_rep1,
            status="Pending with Engg"
        )
        self.client.force_authenticate(user=self.sales_rep1)

        res = self.client.patch(f"/api/enquiries/{enq.id}/", {"status": "Won"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("cannot skip stages", str(res.data))

    def test_document_upload_requires_won_status(self):
        self.client.force_authenticate(user=self.admin)
        enq = Enquiry.objects.create(
            project_number="TISPL-DOC-1", rfq_date=self.today, rfq_due_date=self.tomorrow, rfq_due_time="17:00:00",
            rfq_assign_date=self.today, rfq_no="RFQ-DOC-1", customer=self.customer_a, sbu=self.sbu,
            division=self.division, rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.sales_rep1,
            status="Pending with Engg"
        )

        from django.core.files.uploadedfile import SimpleUploadedFile
        fake_file = SimpleUploadedFile("po.pdf", b"%PDF-1.4 mock content", content_type="application/pdf")

        res = self.client.patch(f"/api/enquiries/{enq.id}/", {"po_document": fake_file}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Won", str(res.data))


    def test_sales_rep_isolation(self):
        enq1 = Enquiry.objects.create(
            project_number="TISPL-REP1-1", rfq_date=self.today, rfq_due_date=self.tomorrow, rfq_due_time="17:00:00",
            rfq_assign_date=self.today, rfq_no="RFQ-R1", customer=self.customer_a, sbu=self.sbu,
            division=self.division, rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.sales_rep1,
            status="Quote Submitted", quote_value=Decimal("10000.00")
        )
        enq2 = Enquiry.objects.create(
            project_number="TISPL-REP2-1", rfq_date=self.today, rfq_due_date=self.tomorrow, rfq_due_time="17:00:00",
            rfq_assign_date=self.today, rfq_no="RFQ-R2", customer=self.customer_b, sbu=self.sbu,
            division=self.division, rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.sales_rep2,
            status="Quote Submitted", quote_value=Decimal("20000.00")
        )

        self.client.force_authenticate(user=self.sales_rep1)

        res = self.client.get("/api/enquiries/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        results = res.data.get("data", {}).get("results", res.data.get("results", []))
        ids = [item["id"] for item in results]
        self.assertIn(enq1.id, ids)
        self.assertNotIn(enq2.id, ids)

        patch_res = self.client.patch(f"/api/enquiries/{enq2.id}/", {"project_name": "Tampered"}, format="json")
        self.assertEqual(patch_res.status_code, status.HTTP_404_NOT_FOUND)

    def test_view_only_access_level_blocks_mutations(self):
        self.client.force_authenticate(user=self.admin_view_only)

        payload = {
            "rfq_no": "RFQ-VO-1", "project_name": "VO Test", "customer": self.customer_a.id,
            "sbu": self.sbu.id, "division": self.division.id, "rfq_type": self.rfq_firm.id,
            "fg_type": self.fg.id, "sales_rep": self.sales_rep1.id, "rfq_date": str(self.today),
            "rfq_due_date": str(self.tomorrow), "rfq_due_time": "17:00:00", "rfq_assign_date": str(self.today),
            "fg_details": [{"fg_part_no": "PART-VO", "qty": 1}],
        }
        res = self.client.post("/api/enquiries/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


    def test_sales_rep_performance_valuations_and_grouping(self):
        Enquiry.objects.create(
            project_number="TISPL-PERF-1", rfq_date=self.today, rfq_due_date=self.tomorrow, rfq_due_time="17:00:00",
            rfq_assign_date=self.today, rfq_no="PERF-1", customer=self.customer_a, sbu=self.sbu,
            division=self.division, rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.sales_rep1,
            status="Won", quote_value=Decimal("100000.00"), po_value=Decimal("95000.00")
        )
        Enquiry.objects.create(
            project_number="TISPL-PERF-2", rfq_date=self.today, rfq_due_date=self.tomorrow, rfq_due_time="17:00:00",
            rfq_assign_date=self.today, rfq_no="PERF-2", customer=self.customer_a, sbu=self.sbu,
            division=self.division, rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.sales_rep1,
            status="Lost", quote_value=Decimal("50000.00"), lost_value=Decimal("45000.00")
        )
        Enquiry.objects.create(
            project_number="TISPL-PERF-3", rfq_date=self.today, rfq_due_date=self.tomorrow, rfq_due_time="17:00:00",
            rfq_assign_date=self.today, rfq_no="PERF-3", customer=self.customer_b, sbu=self.sbu,
            division=self.division, rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.sales_rep1,
            status="Open - L1", quote_value=Decimal("40000.00"), open_l1_value=Decimal("38000.00")
        )
        Enquiry.objects.create(
            project_number="TISPL-PERF-4", rfq_date=self.today, rfq_due_date=self.tomorrow, rfq_due_time="17:00:00",
            rfq_assign_date=self.today, rfq_no="PERF-4", customer=self.customer_b, sbu=self.sbu,
            division=self.division, rfq_type=self.rfq_budget, fg_type=self.fg, sales_rep=self.sales_rep1,
            status="Quote Submitted", quote_value=Decimal("60000.00")
        )
        Enquiry.objects.create(
            project_number="TISPL-PERF-5", rfq_date=self.today, rfq_due_date=self.tomorrow, rfq_due_time="17:00:00",
            rfq_assign_date=self.today, rfq_no="PERF-5", customer=self.customer_b, sbu=self.sbu,
            division=self.division, rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.sales_rep1,
            status="Pending with Engg", quote_value=None, po_value=None, open_l1_value=None, lost_value=None
        )

        self.client.force_authenticate(user=self.admin)
        res = self.client.get("/api/dashboard/sales-rep-performance/?financial_year=all")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data.get("data", {})
        summary = data.get("summary", {})
        results = data.get("results", [])

        self.assertEqual(summary["totalEnquiries"], 5)
        self.assertEqual(summary["wonCount"], 1)
        self.assertEqual(summary["lostCount"], 1)
        self.assertEqual(summary["openL1Count"], 1)
        self.assertEqual(summary["pendingCount"], 1)

        self.assertEqual(summary["totalQuotedValue"], 250000.00)      # 100k + 50k + 40k + 60k
        self.assertEqual(summary["totalBudgetaryValue"], 60000.00)    # 60k
        self.assertEqual(summary["totalPoValue"], 95000.00)           # 95k
        self.assertEqual(summary["totalLostValue"], 45000.00)         # 45k
        self.assertEqual(summary["totalOpenL1Value"], 38000.00)       # 38k

        rep1_row = next((r for r in results if r["username"] == "rep1_test"), None)
        self.assertIsNotNone(rep1_row)
        self.assertEqual(rep1_row["totalEnquiries"], 5)
        self.assertEqual(rep1_row["winRate"], 50.0)  # won / (won + lost + regretted) = 1 / 2 = 50.0%

        custs = rep1_row.get("customers", [])
        self.assertEqual(len(custs), 2)  # Customer Alpha & Customer Beta
        alpha_cust = next((c for c in custs if c["customerName"] == "Customer Alpha"), None)
        self.assertIsNotNone(alpha_cust)
        self.assertEqual(alpha_cust["totalEnquiries"], 2)
        self.assertEqual(float(alpha_cust["values"]["po"]), 95000.00)
        self.assertEqual(float(alpha_cust["values"]["lost"]), 45000.00)

        beta_cust = next((c for c in custs if c["customerName"] == "Customer Beta"), None)
        self.assertIsNotNone(beta_cust)
        self.assertEqual(beta_cust["totalEnquiries"], 3)
        self.assertEqual(float(beta_cust["values"]["openL1"]), 38000.00)
        self.assertEqual(float(beta_cust["values"]["budgetary"]), 60000.00)

        self.client.force_authenticate(user=self.sales_rep1)
        rep_res = self.client.get("/api/dashboard/sales-rep-performance/?financial_year=all")
        self.assertEqual(rep_res.status_code, status.HTTP_200_OK)
        rep_results = rep_res.data.get("data", {}).get("results", [])
        self.assertEqual(len(rep_results), 1)
        self.assertEqual(rep_results[0]["username"], "rep1_test")


    def test_dashboard_stats_and_cache_service(self):
        Enquiry.objects.create(
            project_number="TISPL-FY-OLD", rfq_date=date(2024, 5, 15), rfq_due_date=date(2024, 5, 20),
            rfq_due_time="17:00:00", rfq_assign_date=date(2024, 5, 15), rfq_no="RFQ-OLD",
            customer=self.customer_a, sbu=self.sbu, division=self.division, rfq_type=self.rfq_firm,
            fg_type=self.fg, sales_rep=self.sales_rep1, status="Won", quote_value=Decimal("12000.00"),
            po_value=Decimal("11000.00")
        )
        curr_fy_code = FinancialYearService.get_current_fy_code()
        curr_fy_start = date(int(curr_fy_code.split("-")[0]), 6, 1)
        Enquiry.objects.create(
            project_number="TISPL-FY-CURR", rfq_date=curr_fy_start, rfq_due_date=curr_fy_start + timedelta(days=5),
            rfq_due_time="17:00:00", rfq_assign_date=curr_fy_start, rfq_no="RFQ-CURR",
            customer=self.customer_b, sbu=self.sbu, division=self.division, rfq_type=self.rfq_firm,
            fg_type=self.fg, sales_rep=self.sales_rep2, status="Quote Submitted", quote_value=Decimal("25000.00")
        )

        self.client.force_authenticate(user=self.admin)

        res_all = self.client.get("/api/dashboard/stats/?financial_year=all")
        self.assertEqual(res_all.status_code, status.HTTP_200_OK)
        kpis_all = res_all.data["data"]["kpis"]
        self.assertEqual(kpis_all["totalEnquiryCount"], 2)

        res_old = self.client.get("/api/dashboard/stats/?financial_year=2024-25")
        self.assertEqual(res_old.status_code, status.HTTP_200_OK)
        kpis_old = res_old.data["data"]["kpis"]
        self.assertEqual(kpis_old["totalEnquiryCount"], 1)
        self.assertEqual(float(kpis_old["poValue"]), 11000.00)

        cache_key_old = CacheService.get_dashboard_stats("2024-25", user=self.admin)
        self.assertIsNotNone(cache_key_old)

        res_refresh = self.client.get("/api/dashboard/stats/?financial_year=2024-25&refresh=true")
        self.assertEqual(res_refresh.status_code, status.HTTP_200_OK)
