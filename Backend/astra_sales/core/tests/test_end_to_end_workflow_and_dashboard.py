import json
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.core.cache import cache

from core.models.user import User, RoleChoices
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.rfq import RFQ
from core.models.fg import FG
from core.models.enquiry import Enquiry, EnquiryFGDetail
from core.services.financial_year_service import FinancialYearService


class MemberManagementWorkflowTest(APITestCase):
    """Test user creation and listing workflow across roles."""

    def setUp(self):
        self.superadmin = User.objects.create_user(
            username="superboss", role=RoleChoices.SUPERADMIN, password="Password123!"
        )
        self.sales_rep = User.objects.create_user(
            username="rep_user", role=RoleChoices.SALES_REP, password="Password123!"
        )

    def test_superadmin_creates_and_lists_team_members(self):
        self.client.force_authenticate(user=self.superadmin)

        tracker_payload = {
            "username": "tracker_alice",
            "name": "Alice Tracker",
            "role": RoleChoices.RFQ_TRACKER,
            "password": "SecurePassword1!",
        }
        res = self.client.post("/api/users/", tracker_payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)
        self.assertTrue(res.data.get("success"))

        rep_payload = {
            "username": "rep_bob",
            "name": "Bob Salesman",
            "role": RoleChoices.SALES_REP,
            "password": "SecurePassword1!",
        }
        res = self.client.post("/api/users/", rep_payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)

        admin_payload = {
            "username": "admin_charlie",
            "name": "Charlie Manager",
            "role": RoleChoices.ADMIN,
            "password": "SecurePassword1!",
        }
        res = self.client.post("/api/users/", admin_payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)

        list_res = self.client.get("/api/users/?page=1&page_size=20")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        results = list_res.data["data"]["results"] if "data" in list_res.data else list_res.data.get("results", [])
        usernames = [u["username"] for u in results]
        self.assertIn("tracker_alice", usernames)
        self.assertIn("rep_bob", usernames)
        self.assertIn("admin_charlie", usernames)

        rep_filter_res = self.client.get("/api/users/?role=SALES_REP")
        rep_results = rep_filter_res.data["data"]["results"] if "data" in rep_filter_res.data else rep_filter_res.data.get("results", [])
        rep_usernames = [u["username"] for u in rep_results]
        self.assertIn("rep_bob", rep_usernames)
        self.assertNotIn("tracker_alice", rep_usernames)

    def test_sales_rep_forbidden_from_creating_members(self):
        self.client.force_authenticate(user=self.sales_rep)
        payload = {
            "username": "unauthorized_user",
            "name": "Hacker",
            "role": RoleChoices.ADMIN,
            "password": "Password123!",
        }
        res = self.client.post("/api/users/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class EnquiryLifecycleAndTabsWorkflowTest(APITestCase):
    """
    Test end-to-end workflow transitions across every CRM stage,
    and verify that each enquiry correctly appears in its corresponding tab endpoint.
    """

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_user", role=RoleChoices.ADMIN, password="Password123!"
        )
        self.sales_rep = User.objects.create_user(
            username="primary_rep", role=RoleChoices.SALES_REP, name="John Doe", password="Password123!"
        )

        self.customer = Customer.objects.create(name="Tata Motors")
        self.sbu = SBU.objects.create(name="Aerospace & Defense")
        self.division = Division.objects.create(name="Precision Systems")
        self.rfq_firm = RFQ.objects.create(name="FIRM RFQ")
        self.rfq_budget = RFQ.objects.create(name="BUDGETARY")
        self.fg = FG.objects.create(fg_type="FG-VALVE-01")

        self.today = timezone.now().date()
        self.over_90_days_ago = self.today - timedelta(days=100)

        self.enquiries = {}
        stages = [
            ("Pending with Engg", "PRJ-TEST-1001", "RFQ-1001", self.rfq_firm, {}),
            ("Pending with Costing", "PRJ-TEST-1002", "RFQ-1002", self.rfq_firm, {
                "ed_of_engg": self.today, "actual_date_of_engg": self.today
            }),
            ("Pending with Sales", "PRJ-TEST-1003", "RFQ-1003", self.rfq_firm, {
                "ed_of_engg": self.today, "actual_date_of_engg": self.today,
                "ed_of_costing": self.today, "actual_date_of_costing": self.today,
            }),
            ("Sales to Quote", "PRJ-TEST-1004", "RFQ-1004", self.rfq_firm, {
                "ed_of_sales": self.today, "actual_date_of_sales": self.today,
            }),
            ("Quote Submitted", "PRJ-TEST-1005", "RFQ-1005", self.rfq_firm, {
                "quote_date": self.today, "quote_value": Decimal("100000.00"),
            }),
            ("Open - L1", "PRJ-TEST-1006", "RFQ-1006", self.rfq_firm, {
                "quote_date": self.today, "quote_value": Decimal("150000.00"),
                "open_l1_value": Decimal("140000.00"), "open_l1_date": self.today,
            }),
            ("Won", "PRJ-TEST-1007", "RFQ-1007", self.rfq_firm, {
                "quote_date": self.today, "quote_value": Decimal("200000.00"),
                "po_value": Decimal("195000.00"), "po_no": "PO-TEST-888", "po_receipt_date": self.today,
            }),
            ("Lost", "PRJ-TEST-1008", "RFQ-1008", self.rfq_firm, {
                "quote_date": self.today, "quote_value": Decimal("80000.00"),
                "lost_value": Decimal("80000.00"),
            }),
            ("On Hold", "PRJ-TEST-1009", "RFQ-1009", self.rfq_firm, {
                "quote_date": self.today, "quote_value": Decimal("50000.00"),
            }),
            ("Regretted", "PRJ-TEST-1010", "RFQ-1010", self.rfq_firm, {
                "remarks": "Regretted pre-quote",
            }),
            ("Quote Regretted", "PRJ-TEST-1011", "RFQ-1011", self.rfq_firm, {
                "quote_date": self.today, "quote_value": Decimal("60000.00"),
                "remarks": "Quote rejected by customer",
            }),
            ("Budgetary Quote", "PRJ-TEST-1012", "RFQ-1012", self.rfq_budget, {
                "quote_date": self.today, "quote_value": Decimal("300000.00"),
            }),
            ("Quote Submitted Over 90", "PRJ-TEST-1013", "RFQ-1013", self.rfq_firm, {
                "status": "Quote Submitted",
                "quote_date": self.over_90_days_ago, "quote_value": Decimal("75000.00"),
            }),
        ]

        for stage_info in stages:
            key, prj_num, rfq_no, rfq_type_obj, extra_fields = stage_info
            status_val = extra_fields.pop("status", key)
            enq = Enquiry.objects.create(
                project_number=prj_num,
                rfq_date=self.today,
                rfq_no=rfq_no,
                customer=self.customer,
                sbu=self.sbu,
                project_name=f"Project for {key}",
                division=self.division,
                rfq_due_date=self.today + timedelta(days=7),
                rfq_due_time="17:00:00",
                rfq_assign_date=self.today,
                rfq_type=rfq_type_obj,
                fg_type=self.fg,
                sales_rep=self.sales_rep,
                status=status_val,
                **extra_fields,
            )
            EnquiryFGDetail.objects.create(
                enquiry=enq,
                fg_part_no=f"PART-{prj_num}",
                description="Test Part Description",
                qty=10,
            )
            self.enquiries[key] = enq

        self.client.force_authenticate(user=self.admin)

    def _get_results(self, res):
        if "data" in res.data and isinstance(res.data["data"], dict) and "results" in res.data["data"]:
            return res.data["data"]["results"]
        return res.data.get("results", [])

    def test_enquiries_list_tab(self):
        """Verify the main /enquiries tab fetches enquiries."""
        res = self.client.get("/api/enquiries/?page=1&page_size=50")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        for key, enq in self.enquiries.items():
            self.assertIn(enq.id, returned_ids, f"{key} missing in main enquiries list")

    def test_pending_engg_tab(self):
        """Verify /pending-engg tab: status='Pending with Engg'."""
        res = self.client.get("/api/enquiries/?status=Pending with Engg")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Pending with Engg"].id, returned_ids)
        self.assertNotIn(self.enquiries["Pending with Costing"].id, returned_ids)
        self.assertNotIn(self.enquiries["Won"].id, returned_ids)

    def test_pending_costing_tab(self):
        """Verify /pending-costing tab: status='Pending with Costing'."""
        res = self.client.get("/api/enquiries/?status=Pending with Costing")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Pending with Costing"].id, returned_ids)
        self.assertNotIn(self.enquiries["Pending with Engg"].id, returned_ids)

    def test_sales_to_quote_tab(self):
        """Verify /sales-to-quote tab: status='Sales to Quote'."""
        res = self.client.get("/api/enquiries/?status=Sales to Quote")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Sales to Quote"].id, returned_ids)

    def test_pending_sales_tab(self):
        """Verify /pending-sales tab: status='Pending with Sales'."""
        res = self.client.get("/api/enquiries/?status=Pending with Sales")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Pending with Sales"].id, returned_ids)

    def test_open_l1_tab(self):
        """Verify Open L1 tab: status='Open - L1'&is_pipeline=true."""
        res = self.client.get("/api/enquiries/?status=Open - L1&is_pipeline=true")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Open - L1"].id, returned_ids)
        self.assertNotIn(self.enquiries["Won"].id, returned_ids)

    def test_won_tab(self):
        """Verify Won tab: status='Won'&is_pipeline=true."""
        res = self.client.get("/api/enquiries/?status=Won&is_pipeline=true")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Won"].id, returned_ids)
        self.assertNotIn(self.enquiries["Lost"].id, returned_ids)

    def test_lost_tab(self):
        """Verify Lost tab: status='Lost'&is_pipeline=true."""
        res = self.client.get("/api/enquiries/?status=Lost&is_pipeline=true")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Lost"].id, returned_ids)

    def test_hold_tab(self):
        """Verify Hold tab: status='On Hold'&is_pipeline=true."""
        res = self.client.get("/api/enquiries/?status=On Hold&is_pipeline=true")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["On Hold"].id, returned_ids)

    def test_regretted_tab(self):
        """Verify Regretted tab: status='Regretted'&is_pipeline=true returns both Regretted and Quote Regretted."""
        res = self.client.get("/api/enquiries/?status=Regretted&is_pipeline=true")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Regretted"].id, returned_ids)
        self.assertIn(self.enquiries["Quote Regretted"].id, returned_ids)
        self.assertNotIn(self.enquiries["Won"].id, returned_ids)

    def test_budgetary_quote_tab(self):
        """Verify Budgetary Quote tab: is_budgetary=true&is_pipeline=true returns budgetary enquiries."""
        res = self.client.get("/api/enquiries/?is_budgetary=true&is_pipeline=true")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Budgetary Quote"].id, returned_ids)

    def test_quoted_over_90_tab(self):
        """Verify Quoted Over 90 tab: status='Quote Submitted'&is_pipeline=true&quoted_over_90=true."""
        res = self.client.get(
            "/api/enquiries/?status=Quote Submitted&is_pipeline=true&quoted_over_90=true"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [r["id"] for r in self._get_results(res)]
        self.assertIn(self.enquiries["Quote Submitted Over 90"].id, returned_ids)
        self.assertNotIn(self.enquiries["Quote Submitted"].id, returned_ids)


class DashboardMetricsVerificationTest(APITestCase):
    """
    Test dashboard metrics, KPIs, charts, and sales rep performance calculations.
    """

    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_user(
            username="admin_kpi", role=RoleChoices.ADMIN, password="Password123!"
        )
        self.rep1 = User.objects.create_user(
            username="rep_kpi_1", role=RoleChoices.SALES_REP, name="Rep One", password="Password123!"
        )
        self.rep2 = User.objects.create_user(
            username="rep_kpi_2", role=RoleChoices.SALES_REP, name="Rep Two", password="Password123!"
        )

        self.customer = Customer.objects.create(name="Bharat Dynamics")
        self.sbu = SBU.objects.create(name="Missile Systems")
        self.division = Division.objects.create(name="Propulsion")
        self.rfq_firm = RFQ.objects.create(name="Firm")
        self.rfq_budget = RFQ.objects.create(name="Budgetary RFQ")
        self.fg = FG.objects.create(fg_type="FG-PROP-01")

        self.today = timezone.now().date()
        self.over_90_days_ago = self.today - timedelta(days=95)

        due_date = self.today + timedelta(days=7)
        Enquiry.objects.create(
            project_number="KPI-REP1-1", rfq_date=self.today, rfq_due_date=due_date, rfq_due_time="17:00:00", rfq_assign_date=self.today, rfq_no="R1-1",
            customer=self.customer, sbu=self.sbu, division=self.division,
            rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.rep1,
            status="Won", quote_value=Decimal("50000.00"), po_value=Decimal("48000.00")
        )
        Enquiry.objects.create(
            project_number="KPI-REP1-2", rfq_date=self.today, rfq_due_date=due_date, rfq_due_time="17:00:00", rfq_assign_date=self.today, rfq_no="R1-2",
            customer=self.customer, sbu=self.sbu, division=self.division,
            rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.rep1,
            status="Lost", quote_value=Decimal("30000.00"), lost_value=Decimal("30000.00")
        )
        Enquiry.objects.create(
            project_number="KPI-REP1-3", rfq_date=self.today, rfq_due_date=due_date, rfq_due_time="17:00:00", rfq_assign_date=self.today, rfq_no="R1-3",
            customer=self.customer, sbu=self.sbu, division=self.division,
            rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.rep1,
            status="Regretted"
        )
        Enquiry.objects.create(
            project_number="KPI-REP1-4", rfq_date=self.today, rfq_due_date=due_date, rfq_due_time="17:00:00", rfq_assign_date=self.today, rfq_no="R1-4",
            customer=self.customer, sbu=self.sbu, division=self.division,
            rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.rep1,
            status="Open - L1", quote_value=Decimal("45000.00"), open_l1_value=Decimal("40000.00")
        )

        Enquiry.objects.create(
            project_number="KPI-REP2-1", rfq_date=self.today, rfq_due_date=due_date, rfq_due_time="17:00:00", rfq_assign_date=self.today, rfq_no="R2-1",
            customer=self.customer, sbu=self.sbu, division=self.division,
            rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.rep2,
            status="Quote Regretted", quote_value=Decimal("25000.00")
        )
        Enquiry.objects.create(
            project_number="KPI-REP2-2", rfq_date=self.today, rfq_due_date=due_date, rfq_due_time="17:00:00", rfq_assign_date=self.today, rfq_no="R2-2",
            customer=self.customer, sbu=self.sbu, division=self.division,
            rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.rep2,
            status="On Hold", quote_value=Decimal("50000.00")
        )
        Enquiry.objects.create(
            project_number="KPI-REP2-3", rfq_date=self.today, rfq_due_date=due_date, rfq_due_time="17:00:00", rfq_assign_date=self.today, rfq_no="R2-3",
            customer=self.customer, sbu=self.sbu, division=self.division,
            rfq_type=self.rfq_budget, fg_type=self.fg, sales_rep=self.rep2,
            status="Quote Submitted", quote_value=Decimal("100000.00")
        )
        Enquiry.objects.create(
            project_number="KPI-REP2-4", rfq_date=self.today, rfq_due_date=due_date, rfq_due_time="17:00:00", rfq_assign_date=self.today, rfq_no="R2-4",
            customer=self.customer, sbu=self.sbu, division=self.division,
            rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.rep2,
            status="Quote Submitted", quote_date=self.over_90_days_ago, quote_value=Decimal("20000.00")
        )
        Enquiry.objects.create(
            project_number="KPI-REP2-5", rfq_date=self.today, rfq_due_date=due_date, rfq_due_time="17:00:00", rfq_assign_date=self.today, rfq_no="R2-5",
            customer=self.customer, sbu=self.sbu, division=self.division,
            rfq_type=self.rfq_firm, fg_type=self.fg, sales_rep=self.rep2,
            status="Pending with Engg"
        )

        self.client.force_authenticate(user=self.admin)

    def test_dashboard_stats_kpis(self):
        """Verify all KPI values returned by /api/dashboard/stats/."""
        res = self.client.get("/api/dashboard/stats/?financial_year=all")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data.get("data", res.data)
        kpis = data.get("kpis", {})

        self.assertEqual(kpis["totalEnquiryCount"], 9)

        self.assertEqual(kpis["overallPendingCount"], 1)

        self.assertEqual(kpis["openL1Count"], 1)
        self.assertEqual(Decimal(str(kpis["openL1Value"])), Decimal("40000.00"))

        self.assertEqual(kpis["wonCount"], 1)
        self.assertEqual(Decimal(str(kpis["poValue"])), Decimal("48000.00"))

        self.assertEqual(kpis["lostCount"], 1)
        self.assertEqual(Decimal(str(kpis["lostValue"])), Decimal("30000.00"))

        self.assertEqual(kpis["holdCount"], 1)
        self.assertEqual(Decimal(str(kpis["holdValue"])), Decimal("50000.00"))

        self.assertEqual(kpis["regrettedCount"], 2)

        self.assertEqual(kpis["budgetaryCount"], 1)
        self.assertEqual(Decimal(str(kpis["budgetaryValue"])), Decimal("100000.00"))

        self.assertEqual(kpis["quoted90Count"], 1)

        self.assertEqual(kpis["winRate"], 25.0)

        charts = data.get("charts", {})
        self.assertIn("statusDistribution", charts)
        self.assertIn("pipeline", charts)
        self.assertIn("monthlyTrend", charts)
        self.assertIn("winLossTrend", charts)
        self.assertIn("ageing", charts)
        self.assertIn("salesPerformance", charts)

        statuses_found = {item["status"]: item["value"] for item in charts["statusDistribution"]}
        self.assertEqual(statuses_found.get("Won"), 1)
        self.assertEqual(statuses_found.get("Lost"), 1)
        self.assertEqual(statuses_found.get("Regretted"), 1)
        self.assertEqual(statuses_found.get("Quote Regretted"), 1)
        self.assertEqual(statuses_found.get("Open - L1"), 1)
        self.assertEqual(statuses_found.get("On Hold"), 1)
        self.assertEqual(statuses_found.get("Quote Submitted"), 2)
        self.assertEqual(statuses_found.get("Pending with Engg"), 1)

    def test_sales_rep_performance_metrics(self):
        """Verify /api/dashboard/sales-rep-performance/ calculates accurately per rep."""
        res = self.client.get("/api/dashboard/sales-rep-performance/?financial_year=all")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data.get("data", res.data)
        summary = data.get("summary", {})
        results = data.get("results", [])

        self.assertEqual(summary["totalEnquiries"], 9)
        self.assertEqual(summary["wonCount"], 1)
        self.assertEqual(summary["lostCount"], 1)
        self.assertEqual(summary["regrettedCount"], 2)
        self.assertEqual(summary["openL1Count"], 1)
        self.assertEqual(summary["holdCount"], 1)

        rep1_data = next((r for r in results if r["username"] == "rep_kpi_1"), None)
        self.assertIsNotNone(rep1_data)
        self.assertEqual(rep1_data["totalEnquiries"], 4)
        self.assertEqual(rep1_data["wonCount"], 1)
        self.assertEqual(rep1_data["lostCount"], 1)
        self.assertEqual(rep1_data["regrettedCount"], 1)
        self.assertEqual(rep1_data["openL1Count"], 1)
        self.assertEqual(rep1_data["winRate"], 33.3)
        self.assertEqual(Decimal(str(rep1_data["values"]["po"])), Decimal("48000.00"))
        self.assertEqual(Decimal(str(rep1_data["values"]["openL1"])), Decimal("40000.00"))

        rep2_data = next((r for r in results if r["username"] == "rep_kpi_2"), None)
        self.assertIsNotNone(rep2_data)
        self.assertEqual(rep2_data["totalEnquiries"], 5)
        self.assertEqual(rep2_data["wonCount"], 0)
        self.assertEqual(rep2_data["regrettedCount"], 1)
        self.assertEqual(rep2_data["holdCount"], 1)
        self.assertEqual(rep2_data["pendingCount"], 1)

    def test_dashboard_stats_without_fy_param_defaults_to_all(self):
        """Verify that GET /api/dashboard/stats/ without financial_year query param includes all records."""
        cache.clear()
        res = self.client.get("/api/dashboard/stats/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        kpis = res.data.get("data", {}).get("kpis", {})
        self.assertEqual(kpis["totalEnquiryCount"], 9)
        self.assertEqual(Decimal(str(kpis["lostValue"])), Decimal("30000.00"))

    def test_dashboard_stats_lost_value_isolation(self):
        """Verify lost_value does NOT aggregate values from Won or Open-L1 enquiries."""
        cache.clear()
        Enquiry.objects.filter(status="Won").update(lost_value=Decimal("99999.00"))
        res = self.client.get("/api/dashboard/stats/?financial_year=all")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        kpis = res.data.get("data", {}).get("kpis", {})
        self.assertEqual(Decimal(str(kpis["lostValue"])), Decimal("30000.00"))

    def test_rfq_aging_quote_submitted(self):
        rfq_d = self.today - timedelta(days=25)
        quote_d = self.today - timedelta(days=7)
        enq = Enquiry.objects.create(
            project_number="PRJ-AGING-TEST",
            project_name="Aging Test",
            status=Enquiry.StatusChoices.QUOTE_SUBMITTED,
            rfq_date=rfq_d,
            rfq_due_date=self.today + timedelta(days=7),
            rfq_due_time="17:00:00",
            rfq_assign_date=self.today,
            rfq_no="R-AGING",
            rfq_type=self.rfq_firm,
            fg_type=self.fg,
            quote_date=quote_d,
            sales_rep=self.rep1,
            customer=self.customer,
            sbu=self.sbu,
            division=self.division
        )
        self.assertEqual(enq.rfq_aging, 7)
        enq.status = Enquiry.StatusChoices.PENDING_ENGG
        self.assertEqual(enq.rfq_aging, 25)
        enq.status = Enquiry.StatusChoices.WON
        self.assertEqual(enq.rfq_aging, 25)
        enq.status = Enquiry.StatusChoices.PENDING_SALES
        self.assertEqual(enq.rfq_aging, 25)
        enq.status = Enquiry.StatusChoices.QUOTE_SUBMITTED
        enq.quote_date = None
        enq.actual_date_of_sales = self.today - timedelta(days=4)
        self.assertEqual(enq.rfq_aging, 4)
        enq.actual_date_of_sales = None
        self.assertEqual(enq.rfq_aging, 0)

    def test_edit_project_name_via_api(self):
        enq = Enquiry.objects.create(
            project_number="PRJ-NAME-TEST",
            project_name="Initial Name",
            status=Enquiry.StatusChoices.PENDING_COSTING,
            rfq_date=self.today,
            rfq_due_date=self.today + timedelta(days=7),
            rfq_due_time="17:00:00",
            rfq_assign_date=self.today,
            rfq_no="R-NAME",
            rfq_type=self.rfq_firm,
            fg_type=self.fg,
            sales_rep=self.rep1,
            customer=self.customer,
            sbu=self.sbu,
            division=self.division
        )
        res = self.client.patch(f"/api/enquiries/{enq.id}/", {"project_name": "Updated Reactor Name"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        enq.refresh_from_db()
        self.assertEqual(enq.project_name, "Updated Reactor Name")

        res_blank = self.client.patch(f"/api/enquiries/{enq.id}/", {"project_name": ""}, format="json")
        self.assertEqual(res_blank.status_code, status.HTTP_200_OK)
        enq.refresh_from_db()
        self.assertEqual(enq.project_name, "")

    def test_sales_rep_performance_global_filters(self):
        res_rep = self.client.get(f"/api/dashboard/sales-rep-performance/?sales_rep={self.rep1.id}&financial_year=all")
        self.assertEqual(res_rep.status_code, status.HTTP_200_OK)
        results = res_rep.data.get("data", {}).get("results", [])
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], self.rep1.id)

        res_search = self.client.get("/api/dashboard/sales-rep-performance/?search=rep_kpi_1&financial_year=all")
        self.assertEqual(res_search.status_code, status.HTTP_200_OK)
        search_results = res_search.data.get("data", {}).get("results", [])
        self.assertEqual(len(search_results), 1)
        self.assertEqual(search_results[0]["id"], self.rep1.id)

