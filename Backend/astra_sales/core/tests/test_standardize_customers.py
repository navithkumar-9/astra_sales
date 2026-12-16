from datetime import date, time
from io import StringIO
from django.core.management import call_command
from django.test import TestCase
from core.models.customer import Customer
from core.models.division import Division
from core.models.enquiry import Enquiry
from core.models.fg import FG
from core.models.rfq import RFQ
from core.models.sbu import SBU
from core.models.user import User, RoleChoices
from core.services.customer_normalization import (
    normalize_customer_name,
    standardize_customers_in_db,
)
from core.services.importer.strategies.enquiry_import_strategy import EnquiryImportStrategy


class CustomerNormalizationTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="rep_norm", password="pw", role=RoleChoices.SALES_REP
        )
        self.sbu = SBU.objects.create(name="DEF")
        self.div = Division.objects.create(name="WH")
        self.fg = FG.objects.create(fg_type="Cable")
        self.rfq = RFQ.objects.create(name="Firm")

    def _make_enquiry(self, proj, cust):
        return Enquiry.objects.create(
            project_number=proj,
            project_name=proj,
            rfq_no=proj,
            customer=cust,
            sbu=self.sbu,
            division=self.div,
            rfq_type=self.rfq,
            fg_type=self.fg,
            rfq_date=date(2026, 6, 1),
            rfq_due_date=date(2026, 6, 10),
            rfq_due_time=time(17, 0),
            rfq_assign_date=date(2026, 6, 1),
            sales_rep=self.user,
        )

    def test_normalize_customer_name_canonicalizes_larsen_and_typos(self):
        self.assertEqual(
            normalize_customer_name("LARSEN AND TOUBRO LIMITED-MUMBAI"),
            "LARSEN & TOUBRO LIMITED - Mumbai",
        )
        self.assertEqual(
            normalize_customer_name("Larsen & Toubro Limited-Talegaon"),
            "LARSEN & TOUBRO LIMITED - Talegaon",
        )
        self.assertEqual(
            normalize_customer_name("ALPHA   DESIGN   TECHNNOLOGIES"),
            "ALPHA DESIGN TECHNOLOGIES",
        )
        self.assertEqual(
            normalize_customer_name("ELECTRONICS CORPORTION OF INDIA LIMITED-ECIL"),
            "ELECTRONICS CORPORATION OF INDIA LIMITED-ECIL",
        )
        self.assertEqual(
            normalize_customer_name("Printed Circuits Crop"),
            "Printed Circuits Corp",
        )

    def test_standardize_customers_dry_run_vs_apply_and_merge(self):
        c_mumbai = Customer.objects.create(name="LARSEN AND TOUBRO LIMITED-MUMBAI")
        c_talegaon = Customer.objects.create(name="Larsen & Toubro Limited-Talegaon")
        c_typo = Customer.objects.create(name="ALPHA DESIGN TECHNNOLOGIES")
        c_canon_blr = Customer.objects.create(name="LARSEN & TOUBRO LIMITED - Bangalore")
        c_dup_lt = Customer.objects.create(name="Larsen & Toubro Ltd")

        e1 = self._make_enquiry("TISPL-9001", c_mumbai)
        e2 = self._make_enquiry("TISPL-9002", c_dup_lt)

        dry = standardize_customers_in_db(dry_run=True)
        self.assertTrue(dry["dry_run"])
        self.assertGreaterEqual(len(dry["renamed"]) + len(dry["merged"]), 4)
        self.assertTrue(Customer.objects.filter(pk=c_dup_lt.pk).exists())
        e2.refresh_from_db()
        self.assertEqual(e2.customer_id, c_dup_lt.pk)

        out = StringIO()
        call_command("standardize_customers", stdout=out)
        self.assertIn("APPLIED", out.getvalue())

        c_mumbai.refresh_from_db()
        c_talegaon.refresh_from_db()
        c_typo.refresh_from_db()
        self.assertEqual(c_mumbai.name, "LARSEN & TOUBRO LIMITED - Mumbai")
        self.assertEqual(c_talegaon.name, "LARSEN & TOUBRO LIMITED - Talegaon")
        self.assertEqual(c_typo.name, "ALPHA DESIGN TECHNOLOGIES")

        self.assertFalse(Customer.objects.filter(pk=c_dup_lt.pk).exists())
        e1.refresh_from_db()
        e2.refresh_from_db()
        self.assertEqual(e1.customer_id, c_mumbai.pk)
        self.assertEqual(e2.customer_id, c_canon_blr.pk)

        # Idempotent second run changes nothing
        second = standardize_customers_in_db(dry_run=False)
        self.assertEqual(second["renamed"], [])
        self.assertEqual(second["merged"], [])

    def test_enquiry_import_strategy_uses_canonical_customer(self):
        canon = Customer.objects.create(name="LARSEN & TOUBRO LIMITED - Bangalore")
        strategy = EnquiryImportStrategy()
        strategy.customers_cache = {canon.name.lower(): canon}
        resolved = strategy._get_or_create_customer("  larsen & toubro   ltd ")
        self.assertEqual(resolved.pk, canon.pk)
