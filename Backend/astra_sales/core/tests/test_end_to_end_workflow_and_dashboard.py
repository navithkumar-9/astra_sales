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
        self.assertEqual(summary["winRate"], 25.0)

        rep1_data = next((r for r in results if r["username"] == "rep_kpi_1"), None)
        self.assertIsNotNone(rep1_data)
        self.assertEqual(rep1_data["totalEnquiries"], 4)
        self.assertEqual(rep1_data["wonCount"], 1)
        self.assertEqual(rep1_data["lostCount"], 1)
        self.assertEqual(rep1_data["regrettedCount"], 1)
        self.assertEqual(rep1_data["openL1Count"], 1)
        self.assertEqual(rep1_data["winRate"], 33.3)
        self.assertTrue(rep1_data["customers"])
        for cust_row in rep1_data["customers"]:
            cw = cust_row["wonCount"]
            cl = cust_row["lostCount"]
            cr = cust_row["regrettedCount"]
            expected_cwr = round((cw / (cw + cl + cr)) * 100, 1) if (cw + cl + cr) else 0.0
            self.assertEqual(cust_row["winRate"], expected_cwr)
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


class DynamicFilterOptionsAndFlowIntegrityTest(APITestCase):
    """Verify dynamic /enquiries/filter-options/ facets, sales rep performance extended filters, and export parity."""

    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_user(
            username="dyn_admin", role=RoleChoices.ADMIN, password="Password123!"
        )
        self.rep_a = User.objects.create_user(
            username="dyn_rep_a", name="Alpha Rep", role=RoleChoices.SALES_REP, password="Password123!"
        )
        self.rep_b = User.objects.create_user(
            username="dyn_rep_b", name="Beta Rep", role=RoleChoices.SALES_REP, password="Password123!"
        )
        self.rep_empty = User.objects.create_user(
            username="dyn_rep_empty", name="Empty Rep", role=RoleChoices.SALES_REP, password="Password123!"
        )

        self.cust_a = Customer.objects.create(name="Customer Alpha")
        self.cust_b = Customer.objects.create(name="Customer Beta")
        self.cust_unused = Customer.objects.create(name="Unused Customer")

        self.div_north = Division.objects.create(name="North Division")
        self.div_south = Division.objects.create(name="South Division")

        self.sbu_def = SBU.objects.create(name="Defence SBU")
        self.sbu_ind = SBU.objects.create(name="Industrial SBU")

        self.rfq_firm = RFQ.objects.create(name="FIRM")
        self.fg = FG.objects.create(fg_type="HARNESS")

        self.today = timezone.now().date()
        self.curr_fy = FinancialYearService.get_current_fy_code(self.today)
        fy_start, _ = FinancialYearService.get_fy_date_range(self.curr_fy)
        self.in_curr_fy = fy_start + timedelta(days=10)
        self.prev_fy_date = fy_start - timedelta(days=60)
        self.prev_fy = FinancialYearService.get_current_fy_code(self.prev_fy_date)

        self.enq_won = Enquiry.objects.create(
            project_number="PRJ-DYN-1",
            project_name="Won Project",
            status=Enquiry.StatusChoices.WON,
            rfq_date=self.in_curr_fy,
            rfq_due_date=self.in_curr_fy + timedelta(days=5),
            rfq_due_time="17:00:00",
            rfq_assign_date=self.in_curr_fy,
            rfq_no="RFQ-DYN-WIN",
            rfq_type=self.rfq_firm,
            fg_type=self.fg,
            sales_rep=self.rep_a,
            customer=self.cust_a,
            sbu=self.sbu_def,
            division=self.div_north,
            quote_date=self.in_curr_fy + timedelta(days=15),
            quote_value=Decimal("50000.00"),
            po_value=Decimal("50000.00"),
        )
        EnquiryFGDetail.objects.create(
            enquiry=self.enq_won, fg_part_no="FG-MATCH-01", description="Part 1", qty=2
        )
        EnquiryFGDetail.objects.create(
            enquiry=self.enq_won, fg_part_no="FG-MATCH-02", description="Part 2", qty=3
        )

        self.enq_lost = Enquiry.objects.create(
            project_number="PRJ-DYN-2",
            project_name="Lost Project",
            status=Enquiry.StatusChoices.LOST,
            rfq_date=self.in_curr_fy,
            rfq_due_date=self.in_curr_fy + timedelta(days=9),
            rfq_due_time="17:00:00",
            rfq_assign_date=self.in_curr_fy,
            rfq_no="RFQ-DYN-LOSS",
            rfq_type=self.rfq_firm,
            fg_type=self.fg,
            sales_rep=self.rep_b,
            customer=self.cust_b,
            sbu=self.sbu_ind,
            division=self.div_south,
            quote_date=self.in_curr_fy + timedelta(days=45),
            quote_value=Decimal("20000.00"),
            lost_value=Decimal("20000.00"),
        )

        self.enq_old = Enquiry.objects.create(
            project_number="PRJ-DYN-OLD",
            project_name="Prior FY Won",
            status=Enquiry.StatusChoices.WON,
            rfq_date=self.prev_fy_date,
            rfq_due_date=self.prev_fy_date + timedelta(days=5),
            rfq_due_time="17:00:00",
            rfq_assign_date=self.prev_fy_date,
            rfq_no="RFQ-DYN-OLD",
            rfq_type=self.rfq_firm,
            fg_type=self.fg,
            sales_rep=self.rep_b,
            customer=self.cust_b,
            sbu=self.sbu_ind,
            division=self.div_south,
        )

    def test_filter_options_dynamic_cross_filtering_and_context(self):
        self.client.force_authenticate(user=self.admin)

        res = self.client.get(f"/api/enquiries/filter-options/?financial_year={self.curr_fy}")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data["data"]
        cust_names = [c["name"] for c in data["customers"]]
        self.assertIn("Customer Alpha", cust_names)
        self.assertIn("Customer Beta", cust_names)
        self.assertNotIn("Unused Customer", cust_names)

        # Selecting Customer Alpha dynamically narrows divisions, SBUs, and sales reps,
        # while self-excluding customer so both Alpha and Beta remain selectable.
        res_cust = self.client.get(
            f"/api/enquiries/filter-options/?financial_year={self.curr_fy}&customer={self.cust_a.id}"
        )
        self.assertEqual(res_cust.status_code, status.HTTP_200_OK)
        d_cust = res_cust.data["data"]
        self.assertEqual([c["name"] for c in d_cust["customers"]], ["Customer Alpha", "Customer Beta"])
        self.assertEqual([d["name"] for d in d_cust["divisions"]], ["North Division"])
        self.assertEqual([s["name"] for s in d_cust["sbus"]], ["Defence SBU"])
        self.assertEqual([r["username"] for r in d_cust["sales_reps"]], ["dyn_rep_a"])

        # Status context (e.g., Won stage) narrows all 4 facets to Won enquiries only.
        res_won = self.client.get(
            f"/api/enquiries/filter-options/?financial_year={self.curr_fy}&status=Won"
        )
        self.assertEqual(res_won.status_code, status.HTTP_200_OK)
        d_won = res_won.data["data"]
        self.assertEqual([c["name"] for c in d_won["customers"]], ["Customer Alpha"])
        self.assertEqual([d["name"] for d in d_won["divisions"]], ["North Division"])

        # Previous FY only returns Customer Beta / South Division.
        res_prev = self.client.get(f"/api/enquiries/filter-options/?financial_year={self.prev_fy}")
        self.assertEqual(res_prev.status_code, status.HTTP_200_OK)
        self.assertEqual([c["name"] for c in res_prev.data["data"]["customers"]], ["Customer Beta"])

        # Master data rename reflects dynamically immediately.
        self.cust_a.name = "Customer Alpha Updated"
        self.cust_a.save(update_fields=["name"])
        res_renamed = self.client.get(f"/api/enquiries/filter-options/?financial_year={self.curr_fy}")
        self.assertIn("Customer Alpha Updated", [c["name"] for c in res_renamed.data["data"]["customers"]])

        # include_empty_reps for SalesRepPerformance includes rep_empty when no specific filters exist.
        res_perf_opts = self.client.get(
            f"/api/enquiries/filter-options/?financial_year={self.curr_fy}&include_empty_reps=true"
        )
        self.assertIn("dyn_rep_empty", [r["username"] for r in res_perf_opts.data["data"]["sales_reps"]])

    def test_filter_options_sales_rep_scoping(self):
        self.client.force_authenticate(user=self.rep_a)
        res = self.client.get(f"/api/enquiries/filter-options/?financial_year={self.curr_fy}")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data["data"]
        self.assertEqual([c["name"] for c in data["customers"]], ["Customer Alpha"])
        self.assertEqual([r["username"] for r in data["sales_reps"]], ["dyn_rep_a"])
        self.assertEqual([d["name"] for d in data["divisions"]], ["North Division"])
        self.assertEqual([s["name"] for s in data["sbus"]], ["Defence SBU"])

    def test_sales_rep_performance_extended_filters_and_export_rfq_due_date(self):
        self.client.force_authenticate(user=self.admin)

        # Multi-FG match must NOT double-count totals/quote_value.
        res_fg = self.client.get(
            f"/api/dashboard/sales-rep-performance/?financial_year={self.curr_fy}&fg_part_no=FG-MATCH"
        )
        self.assertEqual(res_fg.status_code, status.HTTP_200_OK)
        fg_results = res_fg.data["data"]["results"]
        self.assertEqual(len(fg_results), 1)
        self.assertEqual(fg_results[0]["username"], "dyn_rep_a")
        self.assertEqual(fg_results[0]["totalEnquiries"], 1)
        self.assertEqual(Decimal(str(res_fg.data["data"]["summary"]["totalPoValue"])), Decimal("50000.00"))

        # Aging filter on SalesRepPerformance.
        res_age = self.client.get(
            f"/api/dashboard/sales-rep-performance/?financial_year={self.curr_fy}&aging_type=enquiry_aging&aging_min=40"
        )
        self.assertEqual(res_age.status_code, status.HTTP_200_OK)
        age_results = res_age.data["data"]["results"]
        self.assertEqual(len(age_results), 1)
        self.assertEqual(age_results[0]["username"], "dyn_rep_b")

        # Export CSV respects rfq_due_date & customer/division/sbu filters.
        due_str = self.enq_won.rfq_due_date.strftime("%Y-%m-%d")
        exp_res = self.client.post(
            "/api/exports/",
            {"format": "csv", "filters": {"financial_year": self.curr_fy, "rfq_due_date": due_str}},
            format="json",
        )
        self.assertEqual(exp_res.status_code, status.HTTP_200_OK)
        csv_body = b"".join(exp_res.streaming_content).decode("utf-8-sig")
        self.assertIn("PRJ-DYN-1", csv_body)
        self.assertNotIn("PRJ-DYN-2", csv_body)


class WinRateFormulaVerificationTest(APITestCase):
    """Explicit verification of Win Rate (%) = [Won / (Won + Lost + Regretted)] * 100 across all endpoints."""

    def test_win_rate_formula_and_consistency(self):
        from core.services.dashboard_service import DashboardService

        self.assertEqual(DashboardService._compute_win_rate(0, 0, 0), 0.0)
        self.assertEqual(DashboardService._compute_win_rate(3, 1, 2), 50.0)
        self.assertEqual(DashboardService._compute_win_rate(2, 3, 2), 28.6)

        admin = User.objects.create_user(username="wr_admin", password="pw", role=RoleChoices.ADMIN)
        rep = User.objects.create_user(username="wr_rep", password="pw", role=RoleChoices.SALES_REP, is_active=True)
        cust_a = Customer.objects.create(name="WR Customer A")
        cust_b = Customer.objects.create(name="WR Customer B")
        sbu = SBU.objects.create(name="WR SBU")
        div = Division.objects.create(name="WR Div")
        rfq = RFQ.objects.create(name="Firm")
        fg = FG.objects.create(fg_type="Harness")
        today = timezone.now().date()

        statuses = [
            (cust_a, Enquiry.StatusChoices.WON),
            (cust_a, Enquiry.StatusChoices.WON),
            (cust_a, Enquiry.StatusChoices.LOST),
            (cust_a, Enquiry.StatusChoices.REGRETTED),
            (cust_a, Enquiry.StatusChoices.QUOTE_REGRETTED),
            (cust_a, Enquiry.StatusChoices.QUOTE_SUBMITTED),  # excluded from denominator
            (cust_a, Enquiry.StatusChoices.OPEN_L1),          # excluded from denominator
            (cust_b, Enquiry.StatusChoices.WON),
            (cust_b, Enquiry.StatusChoices.LOST),
            (cust_b, Enquiry.StatusChoices.ON_HOLD),          # excluded from denominator
        ]
        for idx, (cust, st) in enumerate(statuses, start=1):
            Enquiry.objects.create(
                project_number=f"WR-{idx}",
                project_name=f"WR Proj {idx}",
                rfq_no=f"WR-R-{idx}",
                customer=cust,
                sbu=sbu,
                division=div,
                rfq_type=rfq,
                fg_type=fg,
                status=st,
                rfq_date=today,
                rfq_due_date=today + timedelta(days=7),
                rfq_due_time="17:00:00",
                rfq_assign_date=today,
                sales_rep=rep,
            )

        # Total: Won=3, Lost=2, Regretted=(1 Regretted + 1 Quote Regretted)=2 -> denom=7 -> 42.9%
        cache.clear()
        self.client.force_authenticate(user=admin)

        stats_res = self.client.get("/api/dashboard/stats/?financial_year=all")
        self.assertEqual(stats_res.status_code, status.HTTP_200_OK)
        kpis = stats_res.data["data"]["kpis"]
        self.assertEqual(kpis["wonCount"], 3)
        self.assertEqual(kpis["lostCount"], 2)
        self.assertEqual(kpis["regrettedCount"], 2)
        self.assertEqual(kpis["winRate"], 42.9)

        perf_res = self.client.get("/api/dashboard/sales-rep-performance/?financial_year=all")
        self.assertEqual(perf_res.status_code, status.HTTP_200_OK)
        perf_data = perf_res.data["data"]
        self.assertEqual(perf_data["summary"]["winRate"], 42.9)

        rep_row = perf_data["results"][0]
        self.assertEqual(rep_row["winRate"], 42.9)

        by_cust = {c["customerName"]: c for c in rep_row["customers"]}
        # Cust A: Won=2, Lost=1, Regretted=2 -> 2/5 = 40.0%
        self.assertEqual(by_cust["WR Customer A"]["winRate"], 40.0)
        # Cust B: Won=1, Lost=1, Regretted=0 -> 1/2 = 50.0%
        self.assertEqual(by_cust["WR Customer B"]["winRate"], 50.0)



