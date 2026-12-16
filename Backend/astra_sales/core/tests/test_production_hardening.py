from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from django.core.cache import cache

from core.models.enquiry import Enquiry
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.rfq import RFQ
from core.models.fg import FG
from core.models.activity import Activity
from core.services.enquiry_service import EnquiryService
from core.serializers.enquiry import EnquirySerializer
from core.throttling import TokenBucketRateThrottle
import threading
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from rest_framework_simplejwt.exceptions import TokenError

User = get_user_model()


class ProductionHardeningTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.customer = Customer.objects.create(name="Customer Corp")
        self.sbu = SBU.objects.create(name="Energy SBU")
        self.division = Division.objects.create(name="Turbines")
        self.rfq_type = RFQ.objects.create(name="Firm RFQ")
        self.fg_type = FG.objects.create(fg_type="Rotor")

        self.admin_user = User.objects.create_user(
            username="adminuser", role="ADMIN", password="Password123"
        )
        self.rep1 = User.objects.create_user(
            username="salesrep1", role="SALES_REP", password="Password123"
        )
        self.rep2 = User.objects.create_user(
            username="salesrep2", role="SALES_REP", password="Password123"
        )

        self.enq1 = Enquiry.objects.create(
            project_number="TISPL-5001",
            rfq_date="2026-08-01",
            rfq_no="RFQ-5001",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Rep1 Project",
            division=self.division,
            rfq_due_date="2026-09-01",
            rfq_due_time="17:00:00",
            rfq_assign_date="2026-08-02",
            rfq_type=self.rfq_type,
            fg_type=self.fg_type,
            sales_rep=self.rep1,
            status="Won",
        )

        self.enq2 = Enquiry.objects.create(
            project_number="TISPL-5002",
            rfq_date="2026-08-01",
            rfq_no="RFQ-5002",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Rep2 Project",
            division=self.division,
            rfq_due_date="2026-09-01",
            rfq_due_time="17:00:00",
            rfq_assign_date="2026-08-02",
            rfq_type=self.rfq_type,
            fg_type=self.fg_type,
            sales_rep=self.rep2,
            status="Pending with Engg",
        )

        self.act1 = Activity.objects.create(
            enquiry=self.enq1,
            user=self.rep1,
            activity_type="NOTE",
            description="Rep1 internal note",
        )
        self.act2 = Activity.objects.create(
            enquiry=self.enq2,
            user=self.rep2,
            activity_type="NOTE",
            description="Rep2 internal note",
        )

    def test_atomic_project_number_generation(self):
        """Test server-side atomic generation calculates the next sequence above max."""
        next_num = EnquiryService.generate_next_project_number(prefix="TISPL-")
        self.assertEqual(next_num, "TISPL-5003")

        data = {
            "project_number": "TISPL-5001",
            "rfq_date": "2026-08-05",
            "rfq_no": "RFQ-5003",
            "customer": self.customer,
            "sbu": self.sbu,
            "project_name": "New Project Collision Test",
            "division": self.division,
            "rfq_due_date": "2026-09-15",
            "rfq_due_time": "17:00:00",
            "rfq_assign_date": "2026-08-06",
            "rfq_type": self.rfq_type,
            "fg_type": self.fg_type,
            "sales_rep": self.rep1,
            "status": "Pending with Engg",
            "fg_details": [],
        }
        new_enq = EnquiryService.create_enquiry(data, self.admin_user)
        self.assertNotEqual(new_enq.project_number, "TISPL-5001")
        self.assertEqual(new_enq.project_number, "TISPL-5003")

    def test_concurrent_atomic_sequence_generation_with_redis(self):
        """Verify 50 concurrent requests produce 50 strictly unique sequential project numbers."""

        class MockAtomicRedis:
            def __init__(self):
                self._val = 5002
                self._lock = threading.Lock()
            def incr(self, key):
                with self._lock:
                    self._val += 1
                    return self._val
            def exists(self, key):
                return 1

        mock_redis = MockAtomicRedis()
        with patch('core.services.enquiry_service.get_redis_connection', return_value=mock_redis):
            with ThreadPoolExecutor(max_workers=20) as executor:
                results = list(executor.map(
                    lambda _: EnquiryService.generate_next_project_number(),
                    range(50)
                ))

        self.assertEqual(len(results), 50)
        self.assertEqual(len(set(results)), 50)
        sorted_results = sorted(results)
        self.assertEqual(sorted_results[0], "TISPL-5003")
        self.assertEqual(sorted_results[-1], "TISPL-5052")


    def test_next_project_number_api_endpoint(self):
        """Test GET /api/enquiries/next-project-number/ returns valid payload."""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get("/api/enquiries/next-project-number/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertTrue(data.get("success"))
        self.assertEqual(data["data"]["next_project_number"], "TISPL-5003")
        self.assertEqual(data["data"]["previous_project_number"], "TISPL-5002")

    def test_export_role_scoping_for_sales_rep(self):
        """Verify SALES_REP cannot export enquiries belonging to other representatives."""
        self.client.force_authenticate(user=self.rep1)
        response = self.client.post("/api/exports/", data={}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        content = b"".join(response.streaming_content).decode("utf-8")
        
        self.assertIn("Rep1 Project", content)
        self.assertNotIn("Rep2 Project", content)

    def test_export_unrestricted_for_admin(self):
        """Verify ADMIN can export all enquiries across the company."""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post("/api/exports/", data={}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        content = b"".join(response.streaming_content).decode("utf-8")

        self.assertIn("Rep1 Project", content)
        self.assertIn("Rep2 Project", content)

    def test_activity_role_scoping_for_sales_rep(self):
        """Verify SALES_REP cannot see internal notes on enquiries they do not own."""
        self.client.force_authenticate(user=self.rep1)
        response = self.client.get("/api/activities/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        payload = data.get("data", data)
        results = payload.get("results", payload) if isinstance(payload, dict) else payload
        descriptions = [act["description"] for act in results]

        self.assertIn("Rep1 internal note", descriptions)
        self.assertNotIn("Rep2 internal note", descriptions)

    def test_jwt_logout_endpoint(self):
        """Verify logout endpoint returns 200 OK and blacklists the refresh token."""
        self.client.force_authenticate(user=self.admin_user)
        refresh = RefreshToken.for_user(self.admin_user)
        refresh_str = str(refresh)

        response = self.client.post(
            "/api/logout/", data={"refresh": refresh_str}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        with self.assertRaises(TokenError) as ctx:
            RefreshToken(refresh_str)
        self.assertIn("blacklisted", str(ctx.exception).lower())

    def test_jwt_inactivity_session_lifetimes_and_refresh_expiry(self):
        """Verify 30-min refresh timeout enforcement, rotation, and blacklisting."""
        from datetime import timedelta
        from django.conf import settings
        from rest_framework_simplejwt.backends import TokenBackend

        self.assertEqual(settings.SESSION_INACTIVITY_TIMEOUT_MINUTES, 30)
        self.assertEqual(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"], timedelta(minutes=15))
        self.assertEqual(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"], timedelta(minutes=30))
        self.assertTrue(settings.SIMPLE_JWT["ROTATE_REFRESH_TOKENS"])
        self.assertTrue(settings.SIMPLE_JWT["BLACKLIST_AFTER_ROTATION"])

        refresh = RefreshToken.for_user(self.admin_user)
        original_refresh = str(refresh)

        # Active user refresh succeeds and rotates refresh token
        refresh_res = self.client.post(
            "/api/token/refresh/", data={"refresh": original_refresh}, format="json"
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)
        self.assertIn("refresh", refresh_res.data)
        self.assertNotEqual(refresh_res.data["refresh"], original_refresh)

        # Old refresh token is blacklisted after rotation
        replay_res = self.client.post(
            "/api/token/refresh/", data={"refresh": original_refresh}, format="json"
        )
        self.assertEqual(replay_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Expired (>30 min) refresh token is rejected by /api/token/refresh/
        expired_refresh = RefreshToken.for_user(self.admin_user)
        expired_refresh.set_exp(lifetime=-timedelta(seconds=10))
        expired_res = self.client.post(
            "/api/token/refresh/", data={"refresh": str(expired_refresh)}, format="json"
        )
        self.assertEqual(expired_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_dashboard_stats_role_scoping_bola(self):
        """Verify SALES_REP receives only their assigned enquiries, while ADMIN receives all."""
        self.client.force_authenticate(user=self.admin_user)
        admin_res = self.client.get("/api/dashboard/stats/?financial_year=all")
        self.assertEqual(admin_res.status_code, status.HTTP_200_OK)
        admin_data = admin_res.json()["data"]["kpis"]
        self.assertEqual(admin_data["totalEnquiryCount"], 2)
        self.assertEqual(admin_data["wonCount"], 1)

        self.client.force_authenticate(user=self.rep1)
        rep1_res = self.client.get("/api/dashboard/stats/?financial_year=all")
        self.assertEqual(rep1_res.status_code, status.HTTP_200_OK)
        rep1_data = rep1_res.json()["data"]["kpis"]
        self.assertEqual(rep1_data["totalEnquiryCount"], 1)
        self.assertEqual(rep1_data["wonCount"], 1)

        self.client.force_authenticate(user=self.rep2)
        rep2_res = self.client.get("/api/dashboard/stats/?financial_year=all")
        self.assertEqual(rep2_res.status_code, status.HTTP_200_OK)
        rep2_data = rep2_res.json()["data"]["kpis"]
        self.assertEqual(rep2_data["totalEnquiryCount"], 1)
        self.assertEqual(rep2_data["wonCount"], 0)

    def test_sales_rep_performance_role_scoping_bola(self):
        """Verify SALES_REP sees only their own performance row, while ADMIN sees all reps."""
        self.client.force_authenticate(user=self.admin_user)
        admin_res = self.client.get("/api/dashboard/sales-rep-performance/?financial_year=all")
        self.assertEqual(admin_res.status_code, status.HTTP_200_OK)
        admin_results = admin_res.json()["data"]["results"]
        admin_rep_ids = [r["id"] for r in admin_results]
        self.assertIn(self.rep1.id, admin_rep_ids)
        self.assertIn(self.rep2.id, admin_rep_ids)

        self.client.force_authenticate(user=self.rep1)
        rep1_res = self.client.get("/api/dashboard/sales-rep-performance/?financial_year=all")
        self.assertEqual(rep1_res.status_code, status.HTTP_200_OK)
        rep1_results = rep1_res.json()["data"]["results"]
        self.assertEqual(len(rep1_results), 1)
        self.assertEqual(rep1_results[0]["id"], self.rep1.id)

    def test_file_upload_validation(self):
        """Verify dangerous scripts and executables are rejected on upload."""
        malicious_file = SimpleUploadedFile("exploit.sh", b"#!/bin/bash\necho bad", content_type="application/x-sh")
        serializer = EnquirySerializer(
            instance=self.enq1,
            data={"rfq_document": malicious_file},
            partial=True
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("rfq_document", serializer.errors)
        self.assertIn("Unsupported file format", str(serializer.errors["rfq_document"]))

        exe_file = SimpleUploadedFile("payload.exe", b"MZ...", content_type="application/octet-stream")
        serializer2 = EnquirySerializer(
            instance=self.enq1,
            data={"po_document": exe_file},
            partial=True
        )
        self.assertFalse(serializer2.is_valid())
        self.assertIn("po_document", serializer2.errors)

        valid_pdf = SimpleUploadedFile("drawing.pdf", b"%PDF-1.4...", content_type="application/pdf")
        serializer3 = EnquirySerializer(
            instance=self.enq1,
            data={"rfq_document": valid_pdf},
            partial=True
        )
        self.assertTrue(serializer3.is_valid())

    def test_throttle_rate_limits_configured(self):
        """Verify throttle provides high throughput capacity for authenticated users."""
        throttle = TokenBucketRateThrottle()
        self.assertEqual(throttle.auth_rate_limit, 600)
        self.assertEqual(throttle.auth_bucket_capacity, 120)
        self.assertEqual(throttle.anon_rate_limit, 60)
        self.assertEqual(throttle.anon_bucket_capacity, 30)
