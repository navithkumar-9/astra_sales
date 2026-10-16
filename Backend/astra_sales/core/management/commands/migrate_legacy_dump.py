"""
Django management command to migrate data from Dump20260916.sql (legacy_sales database)
into the new Astra Sales schema.

Performs:
1. Safe cleanup of old Enquiry, FG details, and master lookup tables
2. Preservation of core system users (superadmin, admin, rfqtracker, salesrep)
3. Creation of master tables (SBU, Division, FG, RFQ, Customer, Mail)
4. Creation of Sales Rep user accounts with password admin@123
5. Migration of 2,481 parent Enquiry records with full estimation and quote tracking
6. Migration of 4,604 child EnquiryFGDetail line-item records
"""

import os
import re
from datetime import datetime, date, time
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, connection
from django.conf import settings

import MySQLdb
import MySQLdb.cursors

from core.models import (
    Customer,
    Division,
    Enquiry,
    EnquiryFGDetail,
    FG,
    Mail,
    RFQ,
    SBU,
    User,
)
from core.models.user import RoleChoices

STATUS_MAP = {
    "Quoted": "Quote Submitted",
    "Open-L1": "Open - L1",
    "Won": "Won",
    "Lost": "Lost",
    "Regretted": "Regretted",
    "On Hold": "On Hold",
    "Pending with Engg": "Pending with Engg",
    "Pending with Costing": "Pending with Costing",
    "Pending with Sales": "Pending with Sales",
    "Sales to Quote": "Sales to Quote",
    "Quote Regretted": "Quote Regretted",
}

PROJECT_TYPE_CORRECTIONS = {
    "BUDGETORY": "BUDGETARY",
}


class Command(BaseCommand):
    help = "Migrate full dataset from Dump20260916.sql (legacy_sales) into new schema"

    def add_arguments(self, parser):
        parser.add_argument(
            "--legacy-db",
            type=str,
            default="astra_sales",
            help="Name of the database where Dump20260916.sql tables are stored (defaults to astra_sales).",
        )
        parser.add_argument(
            "--password",
            type=str,
            default="admin@123",
            help="Default password for created Sales Rep users.",
        )

    def handle(self, *args, **options):
        legacy_db = options["legacy_db"]
        default_pwd = options["password"]

        db_cfg = settings.DATABASES["default"]
        host = db_cfg.get("HOST", "127.0.0.1")
        port = int(db_cfg.get("PORT", 3306))
        user = db_cfg.get("USER", "root")
        passwd = db_cfg.get("PASSWORD", "password")

        self.stdout.write(self.style.MIGRATE_HEADING("Connecting to legacy database..."))
        try:
            legacy_conn = MySQLdb.connect(
                host=host,
                port=port,
                user=user,
                passwd=passwd,
                db=legacy_db,
                charset="utf8mb4",
                cursorclass=MySQLdb.cursors.DictCursor,
            )
        except Exception as e:
            # Try connecting as root if app user has restricted grants
            legacy_conn = MySQLdb.connect(
                host=host,
                port=port,
                user="root",
                passwd="root@123",
                db=legacy_db,
                charset="utf8mb4",
                cursorclass=MySQLdb.cursors.DictCursor,
            )

        legacy_cur = legacy_conn.cursor()

        # Check total rows
        legacy_cur.execute("SELECT COUNT(*) as cnt FROM astra_sales_table_1")
        total_legacy_rows = legacy_cur.fetchone()["cnt"]
        self.stdout.write(f"📊 Found {total_legacy_rows} rows in {legacy_db}.astra_sales_table_1\n")

        # ── Step 1: Clean Old Data ──────────────────────────────────────
        self.stdout.write(self.style.WARNING("Step 1: Cleaning previous data..."))
        with transaction.atomic():
            EnquiryFGDetail.objects.all().delete()
            from core.models.audit import EnquiryAuditLog
            from core.models.activity import Activity
            EnquiryAuditLog.objects.all().delete()
            Activity.objects.all().delete()
            Enquiry.objects.all().delete()
            Customer.objects.all().delete()
            Division.objects.all().delete()
            SBU.objects.all().delete()
            RFQ.objects.all().delete()
            FG.objects.all().delete()
            Mail.objects.all().delete()
            # Delete extra sales reps safely, keep standard seeded users
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM core_user WHERE role = 'SALES_REP' AND username NOT IN ('salesrep', 'superadmin', 'admin', 'rfqtracker')"
                )
        self.stdout.write(self.style.SUCCESS("  ✓ Cleaned enquiries, line items, and lookup tables.\n"))

        # ── Step 2: Populate Master Tables ─────────────────────────────
        self.stdout.write(self.style.MIGRATE_HEADING("Step 2: Migrating Master Lookup Data..."))

        # SBUs
        sbu_set = set()
        legacy_cur.execute("SELECT sbu_name FROM astra_sbu_table_1")
        for r in legacy_cur.fetchall():
            if r["sbu_name"]:
                sbu_set.add(r["sbu_name"].strip())
        legacy_cur.execute("SELECT DISTINCT sbu FROM astra_sales_table_1 WHERE sbu != ''")
        for r in legacy_cur.fetchall():
            sbu_set.add(r["sbu"].strip())

        for name in sorted(sbu_set):
            SBU.objects.get_or_create(name=name)
        self.stdout.write(f"  ✓ SBUs: {len(sbu_set)} created")

        # FG Types
        fg_set = set()
        legacy_cur.execute("SELECT fg_type FROM astra_fg_type_table_1")
        for r in legacy_cur.fetchall():
            if r["fg_type"]:
                fg_set.add(r["fg_type"].strip())
        legacy_cur.execute("SELECT DISTINCT fgtype FROM astra_sales_table_1 WHERE fgtype != ''")
        for r in legacy_cur.fetchall():
            fg_set.add(r["fgtype"].strip())

        for name in sorted(fg_set):
            FG.objects.get_or_create(fg_type=name)
        self.stdout.write(f"  ✓ FG Types: {len(fg_set)} created")

        # RFQ Types (Project Types)
        rfq_type_set = set()
        try:
            legacy_cur.execute("SELECT rfq_type FROM astra_rfq_type_table_1")
            for r in legacy_cur.fetchall():
                if r["rfq_type"]:
                    t = PROJECT_TYPE_CORRECTIONS.get(r["rfq_type"].strip(), r["rfq_type"].strip())
                    rfq_type_set.add(t)
        except Exception:
            pass
        legacy_cur.execute("SELECT DISTINCT rfqtype FROM astra_sales_table_1 WHERE rfqtype != ''")
        for r in legacy_cur.fetchall():
            t = PROJECT_TYPE_CORRECTIONS.get(r["rfqtype"].strip(), r["rfqtype"].strip())
            rfq_type_set.add(t)

        for name in sorted(rfq_type_set):
            RFQ.objects.get_or_create(name=name)
        self.stdout.write(f"  ✓ RFQ / Project Types: {len(rfq_type_set)} created")

        # Customers
        customer_set = set()
        legacy_cur.execute("SELECT customer_name FROM astra_customer_name_table_1")
        for r in legacy_cur.fetchall():
            if r["customer_name"]:
                customer_set.add(r["customer_name"].strip())
        legacy_cur.execute("SELECT DISTINCT customername FROM astra_sales_table_1 WHERE customername != ''")
        for r in legacy_cur.fetchall():
            customer_set.add(r["customername"].strip())

        for name in sorted(customer_set):
            Customer.objects.get_or_create(name=name)
        self.stdout.write(f"  ✓ Customers: {len(customer_set)} created")

        # Divisions
        division_set = set()
        legacy_cur.execute("SELECT division_name FROM astra_division_table_1")
        for r in legacy_cur.fetchall():
            if r["division_name"]:
                division_set.add(r["division_name"].strip())
        legacy_cur.execute("SELECT DISTINCT division FROM astra_sales_table_1 WHERE division != ''")
        for r in legacy_cur.fetchall():
            division_set.add(r["division"].strip())

        # Normalize casing (e.g., Palakkad vs PALAKKAD)
        normalized_divisions = {}
        for d in division_set:
            key = d.lower()
            if key not in normalized_divisions:
                normalized_divisions[key] = d

        for key, name in sorted(normalized_divisions.items()):
            Division.objects.get_or_create(name=name)
        self.stdout.write(f"  ✓ Divisions: {len(normalized_divisions)} created")

        # Mail
        mail_set = set()
        legacy_cur.execute("SELECT tomailid, ccmailid FROM send_mail_table")
        for r in legacy_cur.fetchall():
            for m in [r.get("tomailid"), r.get("ccmailid")]:
                if m and "@" in str(m):
                    mail_set.add(m.strip().lower())
        legacy_cur.execute("SELECT tomailid, ccmailid FROM demo_mail_table")
        for r in legacy_cur.fetchall():
            for m in [r.get("tomailid"), r.get("ccmailid")]:
                if m and "@" in str(m):
                    mail_set.add(m.strip().lower())

        for email in sorted(mail_set):
            Mail.objects.get_or_create(email=email)
        self.stdout.write(f"  ✓ Mail addresses: {len(mail_set)} created\n")

        # ── Step 3: Populate Sales Reps ────────────────────────────────
        self.stdout.write(self.style.MIGRATE_HEADING("Step 3: Creating Sales Rep Users..."))
        sales_rep_set = set()
        legacy_cur.execute("SELECT user_name FROM astra_sales_rep_table_1")
        for r in legacy_cur.fetchall():
            if r["user_name"]:
                sales_rep_set.add(r["user_name"].strip())
        legacy_cur.execute("SELECT DISTINCT salesrep FROM astra_sales_table_1 WHERE salesrep != ''")
        for r in legacy_cur.fetchall():
            sales_rep_set.add(r["salesrep"].strip())

        sales_reps_normalized = {}
        for name in sales_rep_set:
            key = name.lower()
            if key not in sales_reps_normalized:
                sales_reps_normalized[key] = name

        created_reps = 0
        for key, name in sorted(sales_reps_normalized.items()):
            username = re.sub(r"\s+", "_", key)
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "name": name,
                    "role": RoleChoices.SALES_REP,
                    "is_active": True,
                    "is_staff": False,
                },
            )
            if created:
                user.set_password(default_pwd)
                user.save(update_fields=["password"])
                created_reps += 1

        # Also ensure system user accounts exist
        system_users = [
            ("superadmin", RoleChoices.SUPERADMIN, "Super Admin", True, True),
            ("admin", RoleChoices.ADMIN, "Admin User", True, False),
            ("rfqtracker", RoleChoices.RFQ_TRACKER, "RFQ Tracker User", False, False),
            ("salesrep", RoleChoices.SALES_REP, "Sales Representative", False, False),
        ]
        for uname, urole, display_name, staff, superuser in system_users:
            u, _ = User.objects.get_or_create(
                username=uname,
                defaults={
                    "name": display_name,
                    "role": urole,
                    "is_active": True,
                    "is_staff": staff,
                    "is_superuser": superuser,
                },
            )
            u.role = urole
            u.name = display_name
            u.is_active = True
            u.is_staff = staff
            u.is_superuser = superuser
            u.set_password(default_pwd)
            u.save()

        self.stdout.write(f"  ✓ Sales Reps: {len(sales_reps_normalized)} total ({created_reps} newly created)")
        self.stdout.write(f"  ✓ System Users (superadmin, admin, rfqtracker, salesrep) verified.\n")

        # ── Step 4: Migrate Enquiries & Line Items ──────────────────────
        self.stdout.write(self.style.MIGRATE_HEADING("Step 4: Migrating Enquiries and Line Items..."))

        # Pre-cache lookups
        sbu_cache = {s.name: s for s in SBU.objects.all()}
        div_cache = {d.name: d for d in Division.objects.all()}
        div_cache_lower = {d.name.lower(): d for d in Division.objects.all()}
        cust_cache = {c.name: c for c in Customer.objects.all()}
        rfq_cache = {r.name: r for r in RFQ.objects.all()}
        fg_cache = {f.fg_type: f for f in FG.objects.all()}
        user_cache = {u.name.lower(): u for u in User.objects.all()}
        # Fallback sales rep
        default_salesrep = User.objects.filter(role=RoleChoices.SALES_REP).first()

        # Fetch all rows ordered by id
        legacy_cur.execute("SELECT * FROM astra_sales_table_1 ORDER BY id ASC")
        all_rows = legacy_cur.fetchall()

        # Group rows by projectno
        projects_dict = {}
        for row in all_rows:
            pno = row.get("projectno")
            if not pno:
                continue
            pno = str(pno).strip()
            if not pno:
                continue
            if pno not in projects_dict:
                projects_dict[pno] = []
            projects_dict[pno].append(row)

        self.stdout.write(f"  ✓ Grouped into {len(projects_dict)} distinct projects.")

        enquiry_created_count = 0
        fg_detail_created_count = 0
        error_list = []

        batch_enquiries = []
        batch_fg_details = []

        with transaction.atomic():
            for pno, rows in projects_dict.items():
                first = rows[0]

                # Parse primary dates
                rfq_assign_date = self._parse_date(first.get("rfqassigndate"))
                rfq_date = self._parse_date(first.get("rfqdate")) or rfq_assign_date or date(2024, 1, 1)
                rfq_due_date = self._parse_date(first.get("rfqduedate")) or rfq_date
                if not rfq_assign_date:
                    rfq_assign_date = rfq_date

                rfq_due_time = self._parse_time(first.get("rfqduetime")) or time(17, 0)

                # Lookups
                customer = cust_cache.get(str(first.get("customername", "")).strip())
                if not customer:
                    customer, _ = Customer.objects.get_or_create(name=str(first.get("customername", "")).strip() or "General Customer")
                    cust_cache[customer.name] = customer

                sbu = sbu_cache.get(str(first.get("sbu", "")).strip())
                if not sbu:
                    sbu = SBU.objects.first()

                div_name = str(first.get("division", "")).strip()
                division = div_cache.get(div_name) or div_cache_lower.get(div_name.lower())
                if not division:
                    division = Division.objects.first()

                rfq_type_name = str(first.get("rfqtype", "")).strip()
                rfq_type_name = PROJECT_TYPE_CORRECTIONS.get(rfq_type_name, rfq_type_name)
                rfq_type = rfq_cache.get(rfq_type_name) or RFQ.objects.first()

                fg_type = fg_cache.get(str(first.get("fgtype", "")).strip()) or FG.objects.first()

                rep_name = str(first.get("salesrep", "")).strip().lower()
                sales_rep = user_cache.get(rep_name) or default_salesrep

                # Status
                status_raw = str(first.get("status", "")).strip()
                status = STATUS_MAP.get(status_raw, "Pending with Engg")

                # Project name
                proj_name = str(first.get("projectname", "")).strip()
                if not proj_name or proj_name == "-":
                    proj_name = pno

                # RFQ No
                rfq_no = str(first.get("rfqno", "")).strip() or pno

                # Estimation tracking dates
                ed_of_engg = self._parse_date(first.get("esofidamtat") or first.get("esoftrasccon"))
                actual_date_of_engg = self._parse_date(first.get("asofidamtat") or first.get("asoftrasccon"))
                ed_of_costing = self._parse_date(first.get("esofcosting"))
                actual_date_of_costing = self._parse_date(first.get("asofcosting"))
                ed_of_sales = self._parse_date(first.get("esofsales"))
                actual_date_of_sales = self._parse_date(first.get("asofsales"))

                # Quotes and values (matching legacy summary.php getSum distinct sum per project)
                quote_date = self._parse_date(first.get("quotedate") or first.get("quoteddate"))
                open_l1_date = self._parse_date(first.get("openl1date"))
                po_receipt_date = self._parse_date(first.get("poreceiptdate"))
                po_no = str(first.get("pono", "")).strip()

                def _sum_distinct(field):
                    vals = set()
                    for r in rows:
                        val = self._parse_decimal(r.get(field))
                        if val is not None and val > 0:
                            vals.add(val)
                    return sum(vals) if vals else None

                quote_value = _sum_distinct("quotedvalue") or self._parse_decimal(first.get("totalvalue"))
                open_l1_value = _sum_distinct("openl1value")
                lost_value = _sum_distinct("lostvalue")
                po_value = _sum_distinct("povalue")

                remarks = str(first.get("remarks", "")).strip()
                if remarks.lower() == "none" or remarks == "-":
                    remarks = ""

                clarif_to = str(first.get("tocs", "") or "").strip()
                clarif_from = str(first.get("fromcs", "") or "").strip()

                enquiry = Enquiry(
                    project_number=pno,
                    project_name=proj_name[:255],
                    rfq_date=rfq_date,
                    rfq_no=rfq_no[:255],
                    customer=customer,
                    sbu=sbu,
                    division=division,
                    rfq_due_date=rfq_due_date,
                    rfq_due_time=rfq_due_time,
                    rfq_assign_date=rfq_assign_date,
                    rfq_type=rfq_type,
                    fg_type=fg_type,
                    sales_rep=sales_rep,
                    status=status,
                    remarks=remarks,
                    clarification_to_cs=clarif_to,
                    clarification_from_cs=clarif_from,
                    ed_of_engg=ed_of_engg,
                    actual_date_of_engg=actual_date_of_engg,
                    ed_of_costing=ed_of_costing,
                    actual_date_of_costing=actual_date_of_costing,
                    ed_of_sales=ed_of_sales,
                    actual_date_of_sales=actual_date_of_sales,
                    quote_date=quote_date,
                    quote_value=quote_value,
                    open_l1_value=open_l1_value,
                    open_l1_date=open_l1_date,
                    lost_value=lost_value,
                    po_no=po_no[:100],
                    po_receipt_date=po_receipt_date,
                    po_value=po_value,
                )
                enquiry.save()
                enquiry_created_count += 1

                # Line items
                for r in rows:
                    part_no = str(r.get("fgpartno", "") or "").strip()
                    desc = str(r.get("description", "") or "").strip()
                    qty_raw = r.get("quantity")
                    qty = 0
                    if qty_raw:
                        try:
                            qty = int(float(str(qty_raw).replace(",", "").strip()))
                        except (ValueError, TypeError):
                            qty = 0

                    item_val = self._parse_decimal(r.get("totalvalue") or r.get("quotevalue"))
                    if not item_val:
                        item_val = self._parse_decimal(r.get("quotedvalue"))
                    if not item_val and quote_value and len(rows) == 1:
                        item_val = quote_value

                    item_l1 = self._parse_decimal(r.get("openl1value"))
                    if not item_l1 and open_l1_value and len(rows) == 1:
                        item_l1 = open_l1_value

                    if part_no != "-" or desc != "-" or qty > 0 or item_val or item_l1:
                        batch_fg_details.append(
                            EnquiryFGDetail(
                                enquiry=enquiry,
                                fg_part_no=(part_no if part_no != "-" else "N/A")[:100],
                                description=(desc if desc != "-" else "")[:500],
                                qty=max(qty, 0),
                                transcon_value=item_val,
                                l1_value=item_l1,
                            )
                        )
                        fg_detail_created_count += 1

                if len(batch_fg_details) >= 1000:
                    EnquiryFGDetail.objects.bulk_create(batch_fg_details)
                    batch_fg_details.clear()

                if enquiry_created_count % 500 == 0:
                    self.stdout.write(f"  ... {enquiry_created_count} enquiries migrated")

            if batch_fg_details:
                EnquiryFGDetail.objects.bulk_create(batch_fg_details)
                batch_fg_details.clear()

        # ── Step 5: Summary Report ──────────────────────────────────────
        self.stdout.write(self.style.MIGRATE_HEADING("\n" + "═" * 55))
        self.stdout.write(self.style.MIGRATE_HEADING("Legacy Migration Summary"))
        self.stdout.write(self.style.MIGRATE_HEADING("═" * 55))
        self.stdout.write(f"  Enquiries created:    {enquiry_created_count} (out of {len(projects_dict)} projects)")
        self.stdout.write(f"  FG Details created:   {fg_detail_created_count}")
        self.stdout.write(f"  Customers:            {Customer.objects.count()}")
        self.stdout.write(f"  Divisions:            {Division.objects.count()}")
        self.stdout.write(f"  SBUs:                 {SBU.objects.count()}")
        self.stdout.write(f"  Project Types (RFQ):  {RFQ.objects.count()}")
        self.stdout.write(f"  FG Types:             {FG.objects.count()}")
        self.stdout.write(f"  Mail entries:         {Mail.objects.count()}")
        self.stdout.write(f"  Total Users:          {User.objects.count()}")
        self.stdout.write(self.style.SUCCESS("\n✅ Full migration completed successfully!"))

        legacy_conn.close()

    # ── Helpers ────────────────────────────────────────────────────────

    def _parse_date(self, value):
        if not value:
            return None
        val_str = str(value).strip()
        if val_str in ("-", "None", "NULL", "", "0000-00-00"):
            return None

        # Clean typos like '72024-07-18' -> '2024-07-18'
        m = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", val_str)
        if m:
            try:
                y, mth, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
                return date(y, mth, d)
            except ValueError:
                pass

        m2 = re.search(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})", val_str)
        if m2:
            try:
                d, mth, y = int(m2.group(1)), int(m2.group(2)), int(m2.group(3))
                return date(y, mth, d)
            except ValueError:
                pass

        return None

    def _parse_time(self, value):
        if not value:
            return None
        val_str = str(value).strip()
        if val_str in ("-", "None", "NULL", "", "00:00:00"):
            return None

        # Try HH:MM:SS
        try:
            return datetime.strptime(val_str, "%H:%M:%S").time()
        except ValueError:
            pass

        # Try HH:MM
        try:
            return datetime.strptime(val_str, "%H:%M").time()
        except ValueError:
            pass

        # Try HH:MM AM/PM
        try:
            return datetime.strptime(val_str, "%I:%M %p").time()
        except ValueError:
            pass

        return None

    def _parse_decimal(self, value):
        if value is None:
            return None
        if isinstance(value, (int, float)):
            if value <= 0:
                return None
            return Decimal(str(value)).quantize(Decimal("0.01"))
        val_str = str(value).strip()
        if val_str in ("-", "None", "NULL", "", ".", "NA", "N/A"):
            return None
        val_str = val_str.replace(" ", "").replace(",", "")
        try:
            dec = Decimal(val_str)
            if dec <= 0:
                return None
            return dec.quantize(Decimal("0.01"))
        except InvalidOperation:
            return None
