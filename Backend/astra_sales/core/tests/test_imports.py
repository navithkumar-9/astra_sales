import io
import os
import csv
import openpyxl
from datetime import date, time
from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from core.models.user import User, RoleChoices
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.fg import FG
from core.models.rfq import RFQ
from core.models.enquiry import Enquiry
from core.models.import_job import ImportJob

from core.services.importer.parsers.csv_parser import CSVParser
from core.services.importer.parsers.excel_parser import ExcelParser
from core.services.importer.templates.template_generator import TemplateGenerator
from core.services.importer.validators.enquiry_validator import EnquiryValidator
from core.services.importer.validators.user_validator import UserValidator
from core.services.importer.validators.master_validator import MasterDataValidator
from core.services.importer.strategies.enquiry_import_strategy import EnquiryImportStrategy
from core.services.importer.strategies.user_import_strategy import UserImportStrategy
from core.services.importer.strategies.master_import_strategy import MasterDataImportStrategy
from core.services.importer.import_service import ImportService


class CSVParserTest(TestCase):
    def setUp(self):
        self.parser = CSVParser()
        self.temp_files = []

    def tearDown(self):
        for path in self.temp_files:
            if os.path.exists(path):
                os.remove(path)

    def _create_temp_csv(self, content_str, encoding="utf-8"):
        path = f"/tmp/test_import_{os.getpid()}_{len(self.temp_files)}.csv"
        with open(path, "w", encoding=encoding) as f:
            f.write(content_str)
        self.temp_files.append(path)
        return path

    def test_parse_valid_csv(self):
        csv_text = "Project Name,RFQ No,Customer Name\nSubsea Valve,RFQ-101,Acme Corp\nActuator,RFQ-102,Beta Ltd\n"
        path = self._create_temp_csv(csv_text)
        rows = list(self.parser.parse(path))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["row_number"], 2)
        self.assertEqual(rows[0]["data"]["project_name"], "Subsea Valve")
        self.assertEqual(rows[1]["data"]["rfq_no"], "RFQ-102")

    def test_skips_hint_instruction_row(self):
        csv_text = (
            "Project Name,RFQ No\n"
            "Required: Project title,Required: RFQ ref\n"
            "Subsea Valve,RFQ-101\n"
        )
        path = self._create_temp_csv(csv_text)
        rows = list(self.parser.parse(path))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["data"]["project_name"], "Subsea Valve")

    def test_handles_bom_encoding(self):
        csv_text = "\ufeffProject Name,RFQ No\nSubsea Valve,RFQ-101\n"
        path = self._create_temp_csv(csv_text, encoding="utf-8-sig")
        rows = list(self.parser.parse(path))
        self.assertEqual(len(rows), 1)
        self.assertIn("project_name", rows[0]["data"])

    def test_count_rows(self):
        csv_text = "ColA,ColB\nVal1,Val2\nVal3,Val4\nVal5,Val6\n"
        path = self._create_temp_csv(csv_text)
        count = self.parser.count_rows(path)
        self.assertEqual(count, 3)


class ExcelParserTest(TestCase):
    def setUp(self):
        self.parser = ExcelParser()
        self.temp_files = []

    def tearDown(self):
        for path in self.temp_files:
            if os.path.exists(path):
                os.remove(path)

    def _create_temp_excel(self, headers, rows):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(headers)
        for r in rows:
            ws.append(r)
        path = f"/tmp/test_import_{os.getpid()}_{len(self.temp_files)}.xlsx"
        wb.save(path)
        self.temp_files.append(path)
        return path

    def test_parse_valid_excel(self):
        headers = ["Customer Name"]
        data = [["Required: Unique customer name"], ["Acme Defense Corp"], ["Zenith Aerospace"]]
        path = self._create_temp_excel(headers, data)
        rows = list(self.parser.parse(path))
        self.assertEqual(len(rows), 2)  # hint row skipped
        self.assertEqual(rows[0]["data"]["customer_name"], "Acme Defense Corp")
        self.assertEqual(rows[1]["data"]["customer_name"], "Zenith Aerospace")

    def test_count_rows_excel(self):
        headers = ["Col1", "Col2"]
        data = [["A", "B"], ["C", "D"], ["E", "F"]]
        path = self._create_temp_excel(headers, data)
        count = self.parser.count_rows(path)
        self.assertEqual(count, 3)


class TemplateGeneratorTest(TestCase):
    def test_generate_csv_all_entities(self):
        entities = ["enquiries", "users", "customers", "sbus", "divisions", "fgs", "rfqs"]
        for ent in entities:
            csv_str = TemplateGenerator.generate_csv(ent)
            self.assertTrue(len(csv_str) > 0)
            lines = csv_str.strip().split("\r\n")
            if len(lines) == 1:
                lines = csv_str.strip().split("\n")
            self.assertGreaterEqual(len(lines), 3)  # header, hint, at least 1 sample

    def test_generate_excel_all_entities(self):
        entities = ["enquiries", "users", "customers", "sbus", "divisions", "fgs", "rfqs"]
        for ent in entities:
            stream = TemplateGenerator.generate_excel(ent)
            self.assertIsInstance(stream, io.BytesIO)
            stream.seek(0)
            wb = openpyxl.load_workbook(stream)
            ws = wb.active
            self.assertGreaterEqual(ws.max_row, 3)

    def test_enquiry_template_includes_project_number(self):
        from core.services.importer.templates.template_generator import TEMPLATE_DEFINITIONS
        defs = TEMPLATE_DEFINITIONS["enquiries"]
        self.assertEqual(defs["headers"][0], "Project Number")
        self.assertTrue(defs["hints"][0].startswith("Project number"))
        self.assertEqual(defs["samples"][0][0], "TISPL-4001")

        csv_str = TemplateGenerator.generate_csv("enquiries")
        first_line = csv_str.strip().splitlines()[0]
        self.assertTrue(first_line.startswith("Project Number"))


class ValidatorsTest(TestCase):
    def test_enquiry_validator(self):
        validator = EnquiryValidator()

        # Valid row in Sales to Quote stage with complete estimation dates
        valid_row = {
            "project_number": "TISPL-4001",
            "project_name": "Turbine Valve",
            "rfq_no": "RFQ-999",
            "customer_name": "Bharat Electronics",
            "rfq_date": "2026-03-15",
            "status": "sales to quote",
            "expected_date_of_engineering": "2026-03-18",
            "actual_date_of_engineering": "2026-03-20",
            "engineering_remarks": "Engg approved",
            "expected_date_of_costing": "2026-03-22",
            "actual_date_of_costing": "2026-03-23",
            "costing_remarks": "Costing approved",
            "expected_date_of_sales": "2026-03-25",
            "actual_date_of_sales": "2026-03-25",
            "sales_remarks": "Ready to quote",
        }
        is_valid, cleaned, err = validator.validate_row(valid_row, row_num=2)
        self.assertTrue(is_valid)
        self.assertEqual(cleaned["status"], "Sales to Quote")
        self.assertEqual(cleaned["rfq_date"], date(2026, 3, 15))
        self.assertEqual(cleaned["ed_of_engg"], date(2026, 3, 18))
        self.assertEqual(cleaned["actual_date_of_engg"], date(2026, 3, 20))
        self.assertEqual(cleaned["engg_remarks"], "Engg approved")
        self.assertEqual(cleaned["ed_of_costing"], date(2026, 3, 22))
        self.assertEqual(cleaned["actual_date_of_costing"], date(2026, 3, 23))
        self.assertEqual(cleaned["ed_of_sales"], date(2026, 3, 25))
        self.assertEqual(cleaned["actual_date_of_sales"], date(2026, 3, 25))

        # Missing required field (Project Name)
        invalid_row = {"project_name": "", "rfq_no": "RFQ-1"}
        is_valid, cleaned, err = validator.validate_row(invalid_row, row_num=3)
        self.assertFalse(is_valid)
        self.assertIn("Project Name", err)

        # Invalid date format
        bad_date_row = {
            "project_name": "Test",
            "rfq_no": "RFQ-1",
            "customer_name": "Cust",
            "rfq_date": "invalid-date",
        }
        is_valid, cleaned, err = validator.validate_row(bad_date_row, row_num=4)
        self.assertFalse(is_valid)
        self.assertIn("Invalid date format", err)

    def test_enquiry_validator_project_number(self):
        validator = EnquiryValidator()

        # Valid custom project_number
        row = {
            "project_number": "PRJ-9999",
            "project_name": "Test Project",
            "customer_name": "Test Customer",
        }
        is_valid, cleaned, err = validator.validate_row(row, row_num=2)
        self.assertTrue(is_valid)
        self.assertEqual(cleaned["project_number"], "PRJ-9999")

        # Excel numeric float format handled cleanly
        row_num = {
            "project_number": 4001.0,
            "project_name": "Test Project",
            "customer_name": "Test Customer",
        }
        is_valid, cleaned, err = validator.validate_row(row_num, row_num=3)
        self.assertTrue(is_valid)
        self.assertEqual(cleaned["project_number"], "4001")

        # Null/empty/dash values mapped to None
        for empty_val in ["", "-", "none", "None", "na", "n/a", "null"]:
            row_empty = {
                "project_number": empty_val,
                "project_name": "Test Project",
                "customer_name": "Test Customer",
            }
            is_valid, cleaned, err = validator.validate_row(row_empty, row_num=4)
            self.assertTrue(is_valid)
            self.assertIsNone(cleaned["project_number"])

        # Project number exceeding 50 chars rejected
        row_too_long = {
            "project_number": "P" * 51,
            "project_name": "Test Project",
            "customer_name": "Test Customer",
        }
        is_valid, cleaned, err = validator.validate_row(row_too_long, row_num=5)
        self.assertFalse(is_valid)
        self.assertIn("exceeds maximum length of 50 characters", err)

    def test_stage_dependency_rules(self):
        validator = EnquiryValidator()

        # Rule 1: Pending with Costing when Actual Date of Engineering is empty must fail
        row_costing_no_engg = {
            "project_name": "Actuator",
            "rfq_no": "RFQ-C1",
            "customer_name": "Customer A",
            "status": "Pending with Costing",
            "expected_date_of_costing": "2026-10-05",
        }
        is_valid, _, err = validator.validate_row(row_costing_no_engg, row_num=2)
        self.assertFalse(is_valid)
        self.assertIn("When 'Actual Date of Engineering' is empty, status must be 'Pending with Engg'", err)

        # Rule 2: Pending with Sales when Actual Date of Costing is empty must fail
        row_sales_no_costing = {
            "project_name": "Actuator",
            "rfq_no": "RFQ-C2",
            "customer_name": "Customer A",
            "status": "Pending with Sales",
            "expected_date_of_engineering": "2026-10-01",
            "actual_date_of_engineering": "2026-10-02",
        }
        is_valid, _, err = validator.validate_row(row_sales_no_costing, row_num=3)
        self.assertFalse(is_valid)
        self.assertIn("When 'Actual Date of Costing' is empty, status must be 'Pending with Costing'", err)

        # Rule 3: Quote Submitted when Quote Value is empty must fail
        row_quote_no_tracking = {
            "project_name": "Actuator",
            "rfq_no": "RFQ-C3",
            "customer_name": "Customer A",
            "status": "Quote Submitted",
            "expected_date_of_engineering": "2026-10-01",
            "actual_date_of_engineering": "2026-10-02",
            "expected_date_of_costing": "2026-10-03",
            "actual_date_of_costing": "2026-10-04",
            "expected_date_of_sales": "2026-10-05",
            "actual_date_of_sales": "2026-10-05",
        }
        is_valid, _, err = validator.validate_row(row_quote_no_tracking, row_num=4)
        self.assertFalse(is_valid)
        self.assertIn("'Quote Value (₹)' is empty. When Quote Value is empty, status must be 'Sales to Quote'", err)

        # Rule 4: Won without PO details must fail
        row_won_no_po = {
            "project_name": "Actuator",
            "rfq_no": "RFQ-C4",
            "customer_name": "Customer A",
            "status": "Won",
            "expected_date_of_engineering": "2026-10-01",
            "actual_date_of_engineering": "2026-10-02",
            "expected_date_of_costing": "2026-10-03",
            "actual_date_of_costing": "2026-10-04",
            "expected_date_of_sales": "2026-10-05",
            "actual_date_of_sales": "2026-10-05",
            "quote_date": "2026-10-06",
            "quote_value": "50000.00",
        }
        is_valid, _, err = validator.validate_row(row_won_no_po, row_num=5)
        self.assertFalse(is_valid)
        self.assertIn("Purchase Order details", err)

        # Rule 5: Auto-derivation when status is omitted
        # Empty actual engg -> Pending with Engg
        row_auto_engg = {"project_name": "P1", "rfq_no": "R1", "customer_name": "C1"}
        ok, c, _ = validator.validate_row(row_auto_engg, 6)
        self.assertTrue(ok)
        self.assertEqual(c["status"], "Pending with Engg")

        # Actual engg filled -> Pending with Costing
        row_auto_costing = {"project_name": "P2", "rfq_no": "R2", "customer_name": "C1", "actual_date_of_engg": "2026-10-01"}
        ok, c, _ = validator.validate_row(row_auto_costing, 7)
        self.assertTrue(ok)
        self.assertEqual(c["status"], "Pending with Costing")

        # Actual engg & costing filled -> Pending with Sales
        row_auto_sales = {"project_name": "P3", "rfq_no": "R3", "customer_name": "C1", "actual_date_of_engg": "2026-10-01", "actual_date_of_costing": "2026-10-02"}
        ok, c, _ = validator.validate_row(row_auto_sales, 8)
        self.assertTrue(ok)
        self.assertEqual(c["status"], "Pending with Sales")

        # Actual engg, costing & sales filled, no quote value -> Sales to Quote
        row_auto_s2q = {"project_name": "P4", "rfq_no": "R4", "customer_name": "C1", "actual_date_of_engg": "2026-10-01", "actual_date_of_costing": "2026-10-02", "actual_date_of_sales": "2026-10-03"}
        ok, c, _ = validator.validate_row(row_auto_s2q, 9)
        self.assertTrue(ok)
        self.assertEqual(c["status"], "Sales to Quote")

        # Quote value filled -> Quote Submitted
        row_auto_qs = {"project_name": "P5", "rfq_no": "R5", "customer_name": "C1", "actual_date_of_engg": "2026-10-01", "actual_date_of_costing": "2026-10-02", "actual_date_of_sales": "2026-10-03", "quote_value": "15000"}
        ok, c, _ = validator.validate_row(row_auto_qs, 10)
        self.assertTrue(ok)
        self.assertEqual(c["status"], "Quote Submitted")

    def test_user_validator(self):
        validator = UserValidator()

        # Valid user row
        valid_row = {
            "username": "sarah_connor",
            "full_name": "Sarah Connor",
            "role": "SALES_REP",
            "password": "secretpassword",
            "is_active": "True",
        }
        is_valid, cleaned, err = validator.validate_row(valid_row, row_num=2)
        self.assertTrue(is_valid)
        self.assertEqual(cleaned["role"], "SALES_REP")
        self.assertTrue(cleaned["is_active"])

        # Invalid role
        bad_role_row = {
            "username": "john_doe",
            "full_name": "John Doe",
            "role": "SUPERUSER_CUSTOM",
        }
        is_valid, cleaned, err = validator.validate_row(bad_role_row, row_num=3)
        self.assertFalse(is_valid)
        self.assertIn("Invalid Role", err)

    def test_master_data_validator(self):
        validator = MasterDataValidator("customers")
        is_valid, cleaned, err = validator.validate_row({"customer_name": "Apex Engineering"}, row_num=2)
        self.assertTrue(is_valid)
        self.assertEqual(cleaned["name"], "Apex Engineering")

        is_valid, cleaned, err = validator.validate_row({"customer_name": ""}, row_num=3)
        self.assertFalse(is_valid)
        self.assertIn("cannot be blank", err)


class StrategiesTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_user",
            role=RoleChoices.SUPERADMIN,
            password="testpassword",
        )
        self.sales_rep = User.objects.create_user(
            username="rep_user",
            role=RoleChoices.SALES_REP,
            password="testpassword",
        )

    def test_master_data_strategy_import(self):
        job = ImportJob.objects.create(user=self.admin, entity_type="sbus")
        strategy = MasterDataImportStrategy("sbus")
        strategy.prepare(job)

        batch = [
            {"row_number": 2, "data": {"name": "AEROSPACE"}},
            {"row_number": 3, "data": {"name": "DEFENCE"}},
            {"row_number": 4, "data": {"name": "AEROSPACE"}},  # duplicate should be handled idempotently
        ]
        res = strategy.process_batch(batch, job)
        self.assertEqual(res["success_count"], 2)
        self.assertEqual(res["error_count"], 0)
        self.assertTrue(SBU.objects.filter(name="AEROSPACE").exists())
        self.assertTrue(SBU.objects.filter(name="DEFENCE").exists())

    def test_user_strategy_import(self):
        job = ImportJob.objects.create(user=self.admin, entity_type="users")
        strategy = UserImportStrategy()
        strategy.prepare(job)

        batch = [
            {"row_number": 2, "data": {
                "username": "new_rep1",
                "name": "New Rep One",
                "role": "SALES_REP",
                "password": "Password123",
                "is_active": True,
            }},
            {"row_number": 3, "data": {
                "username": "admin_user",  # duplicate username
                "name": "Duplicate Admin",
                "role": "ADMIN",
                "password": "Password123",
                "is_active": True,
            }},
        ]
        res = strategy.process_batch(batch, job)
        self.assertEqual(res["success_count"], 1)
        self.assertEqual(res["error_count"], 1)
        self.assertTrue(User.objects.filter(username="new_rep1").exists())

    def test_enquiry_strategy_batch_import(self):
        job = ImportJob.objects.create(user=self.sales_rep, entity_type="enquiries")
        strategy = EnquiryImportStrategy()
        strategy.prepare(job)

        batch = [
            {"row_number": 2, "data": {
                "project_number": "TISPL-4001",
                "project_name": "Subsea Actuator Assembly",
                "rfq_no": "RFQ-SEA-001",
                "customer_name": "Offshore Energy Ltd",
                "sbu_name": "ENERGY",
                "division_name": "SUBSEA",
                "rfq_type_name": "FIRM",
                "status": "Pending with Sales",
                "sales_rep_username": "",  # Blank, should self-assign to sales_rep
                "quote_value": 75000.0,
                "fg_part_no": "FG-PART-99",
                "fg_description": "High pressure actuator",
                "fg_qty": 5,
            }},
            {"row_number": 3, "data": {
                "project_number": "TISPL-4002",
                "project_name": "Missile Sensor",
                "rfq_no": "RFQ-DEF-002",
                "customer_name": "Defence Research Org",
                "status": "Sales to Quote",
                "sales_rep_username": "rep_user",
            }},
        ]
        res = strategy.process_batch(batch, job)
        strategy.finalize(job)

        self.assertEqual(res["success_count"], 2)
        self.assertEqual(res["error_count"], 0)
        self.assertEqual(Enquiry.objects.filter(customer__name="Offshore Energy Ltd").count(), 1)
        enq = Enquiry.objects.get(customer__name="Offshore Energy Ltd")
        self.assertEqual(enq.sales_rep, self.sales_rep)
        self.assertEqual(enq.project_number, "TISPL-4001")
        self.assertEqual(enq.fg_details.count(), 1)
        self.assertEqual(enq.fg_details.first().fg_part_no, "FG-PART-99")
        self.assertEqual(enq.fg_details.first().qty, 5)

    def test_enquiry_strategy_mysql_bulk_create_without_pk_emulation(self):
        """
        Emulate MySQL engine where bulk_create returns instances with pk=None.
        Verifies that line items are saved with enquiry_id without 'unsaved related object' error.
        """
        from unittest.mock import patch

        job = ImportJob.objects.create(user=self.admin, entity_type="enquiries")
        strategy = EnquiryImportStrategy()
        strategy.prepare(job)

        batch = [
            {"row_number": 2, "data": {
                "project_number": "TISPL-4003",
                "project_name": "MySQL Emulated Project",
                "rfq_no": "RFQ-MYSQL-001",
                "customer_name": "MySQL Test Customer",
                "fg_part_no": "PART-MYSQL-01",
                "fg_desc": "MySQL part description",
                "fg_qty": 10,
            }}
        ]

        original_bulk_create = Enquiry.objects.bulk_create

        def mock_bulk_create(objs, *args, **kwargs):
            result = original_bulk_create(objs, *args, **kwargs)
            # Emulate MySQL by stripping in-memory PK
            for obj in result:
                obj.pk = None
                obj.id = None
            return result

        with patch.object(Enquiry.objects, "bulk_create", side_effect=mock_bulk_create):
            res = strategy.process_batch(batch, job)

        self.assertEqual(res["success_count"], 1)
        self.assertEqual(res["error_count"], 0)
        enq = Enquiry.objects.get(rfq_no="RFQ-MYSQL-001")
        self.assertEqual(enq.fg_details.count(), 1)
        self.assertEqual(enq.fg_details.first().fg_part_no, "PART-MYSQL-01")
        self.assertEqual(enq.fg_details.first().qty, 10)

    def test_enquiry_strategy_with_custom_project_number(self):
        job = ImportJob.objects.create(user=self.admin, entity_type="enquiries")
        strategy = EnquiryImportStrategy()
        strategy.prepare(job)

        batch = [
            {"row_number": 2, "data": {
                "project_number": "CUSTOM-PRJ-101",
                "project_name": "Custom Project 101",
                "customer_name": "Customer X",
            }},
            {"row_number": 3, "data": {
                # Blank project_number -> auto-generates
                "project_name": "Auto Project 102",
                "customer_name": "Customer Y",
            }},
        ]
        res = strategy.process_batch(batch, job)
        self.assertEqual(res["success_count"], 2)
        self.assertEqual(res["error_count"], 0)

        enq1 = Enquiry.objects.get(project_name="Custom Project 101")
        self.assertEqual(enq1.project_number, "CUSTOM-PRJ-101")

        enq2 = Enquiry.objects.get(project_name="Auto Project 102")
        self.assertTrue(enq2.project_number.startswith("TISPL-"))

    def test_enquiry_strategy_duplicate_project_number_rejected(self):
        # Create existing enquiry in DB
        customer = Customer.objects.create(name="Existing Customer")
        sbu = SBU.objects.create(name="EXISTING_SBU")
        division = Division.objects.create(name="EXISTING_DIV")
        rfq_type = RFQ.objects.create(name="FIRM")
        fg_type = FG.objects.create(fg_type="EXISTING_FG")
        Enquiry.objects.create(
            project_number="DUPLICATE-PRJ-999",
            project_name="Existing Project",
            rfq_no="RFQ-EXISTING",
            customer=customer,
            sbu=sbu,
            division=division,
            rfq_type=rfq_type,
            fg_type=fg_type,
            sales_rep=self.admin,
            rfq_date=date.today(),
            rfq_due_date=date.today(),
            rfq_due_time=time(17, 0),
            rfq_assign_date=date.today(),
        )

        job = ImportJob.objects.create(user=self.admin, entity_type="enquiries")
        strategy = EnquiryImportStrategy()
        strategy.prepare(job)

        # Batch contains a row with DB duplicate, and two rows with in-batch duplicates
        batch = [
            {"row_number": 2, "data": {
                "project_number": "DUPLICATE-PRJ-999",
                "project_name": "Colliding Project",
                "customer_name": "Customer X",
            }},
            {"row_number": 3, "data": {
                "project_number": "IN-BATCH-DUP-01",
                "project_name": "Batch Dup 1",
                "customer_name": "Customer Y",
            }},
            {"row_number": 4, "data": {
                "project_number": "IN-BATCH-DUP-01",
                "project_name": "Batch Dup 2",
                "customer_name": "Customer Z",
            }},
        ]
        res = strategy.process_batch(batch, job)
        self.assertEqual(res["success_count"], 1)  # only row 3 succeeds
        self.assertEqual(res["error_count"], 2)   # row 2 and row 4 fail
        self.assertIn("already exists", res["errors"][0]["error"])
        self.assertIn("already exists", res["errors"][1]["error"])



class ImportAPITest(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin",
            role=RoleChoices.ADMIN,
            password="adminpassword",
        )
        self.sales_rep = User.objects.create_user(
            username="rep",
            role=RoleChoices.SALES_REP,
            password="reppassword",
        )

    def test_template_download_permissions(self):
        # Sales Rep can download enquiry template
        self.client.force_authenticate(user=self.sales_rep)
        res = self.client.get("/api/imports/template/?entity=enquiries&format=csv")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("attachment", res["Content-Disposition"])

        # Sales Rep CANNOT download user template (restricted to Admins)
        res = self.client.get("/api/imports/template/?entity=users&format=csv")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # Admin CAN download user template
        self.client.force_authenticate(user=self.admin)
        res = self.client.get("/api/imports/template/?entity=users&format=xlsx")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_upload_and_status_api(self):
        self.client.force_authenticate(user=self.admin)

        csv_content = (
            "Customer Name\n"
            "Required: Unique customer name\n"
            "Titan Industries\n"
            "L&T Defence\n"
        )
        uploaded_file = SimpleUploadedFile(
            "customers.csv",
            csv_content.encode("utf-8"),
            content_type="text/csv",
        )

        res = self.client.post(
            "/api/imports/upload/",
            {"file": uploaded_file, "entity_type": "customer"},
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_202_ACCEPTED)
        job_id = res.data["data"]["id"]

        # Check status API
        res_status = self.client.get(f"/api/imports/{job_id}/status/")
        self.assertEqual(res_status.status_code, status.HTTP_200_OK)
        self.assertIn("status", res_status.data["data"])

        # Check errors CSV API
        res_errors = self.client.get(f"/api/imports/{job_id}/errors/")
        self.assertEqual(res_errors.status_code, status.HTTP_200_OK)
        self.assertEqual(res_errors["Content-Type"], "text/csv; charset=utf-8")


class AllSampleTemplatesImportTest(TestCase):
    """
    Forensic test verifying that EVERY sample template provided in the system
    (Enquiries, Users, Customers, SBUs, Divisions, FGs, RFQs)
    imports cleanly with 100% success and zero errors in both Excel (.xlsx) and CSV (.csv) formats.
    """

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_importer",
            role=RoleChoices.SUPERADMIN,
            password="adminpassword123",
        )
        # Create salesrep user if referenced in sample enquiries
        self.salesrep, _ = User.objects.get_or_create(
            username="salesrep",
            defaults={"name": "Sales Representative", "role": RoleChoices.SALES_REP, "password": "password123"}
        )

    def test_all_sample_excel_templates_import_successfully(self):
        entities = ["customers", "sbus", "divisions", "fgs", "rfqs", "users", "enquiries"]
        for entity in entities:
            stream = TemplateGenerator.generate_excel(entity)
            stream.seek(0)
            file_obj = SimpleUploadedFile(
                name=f"{entity}_template.xlsx",
                content=stream.read(),
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            job = ImportService.create_import_job(
                user=self.admin,
                file_obj=file_obj,
                entity_type=entity,
            )
            completed_job = ImportService.execute_import_job(job.id)

            self.assertEqual(
                completed_job.status,
                "COMPLETED",
                f"Excel import failed for entity '{entity}'. Errors: {completed_job.error_log}",
            )
            self.assertEqual(
                completed_job.error_count,
                0,
                f"Excel import had error_count > 0 for '{entity}': {completed_job.error_log}",
            )
            self.assertGreater(
                completed_job.success_count,
                0,
                f"Excel import had 0 success_count for '{entity}'",
            )

    def test_all_sample_csv_templates_import_successfully(self):
        entities = ["customers", "sbus", "divisions", "fgs", "rfqs", "users", "enquiries"]
        for entity in entities:
            csv_str = TemplateGenerator.generate_csv(entity)
            file_obj = SimpleUploadedFile(
                name=f"{entity}_template.csv",
                content=csv_str.encode("utf-8-sig"),
                content_type="text/csv",
            )
            job = ImportService.create_import_job(
                user=self.admin,
                file_obj=file_obj,
                entity_type=entity,
            )
            completed_job = ImportService.execute_import_job(job.id)

            self.assertEqual(
                completed_job.status,
                "COMPLETED",
                f"CSV import failed for entity '{entity}'. Errors: {completed_job.error_log}",
            )
            self.assertEqual(
                completed_job.error_count,
                0,
                f"CSV import had error_count > 0 for '{entity}': {completed_job.error_log}",
            )
            self.assertGreater(
                completed_job.success_count,
                0,
                f"CSV import had 0 success_count for '{entity}'",
            )

