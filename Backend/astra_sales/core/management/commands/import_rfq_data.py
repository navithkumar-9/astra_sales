"""
Django management command to import RFQ data from Total-RFQ.xlsx
into the Astra Sales database.

Usage:
    python manage.py import_rfq_data
    python manage.py import_rfq_data --file /path/to/Total-RFQ.xlsx
    python manage.py import_rfq_data --dry-run
"""

import os
import re
from datetime import datetime, date, time
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

import openpyxl

from core.models import (
    Customer,
    Division,
    Enquiry,
    FG,
    RFQ,
    SBU,
    User,
)
from core.models.user import RoleChoices


# ──────────────────────────────────────────────
# Status mapping: Excel value → Model StatusChoices value
# ──────────────────────────────────────────────
STATUS_MAP = {
    "Pending with Engg": "Pending with Engg",
    "Pending with Costing": "Pending with Costing",
    "Sales to Quote": "Sales to Quote",
    "Quoted": "Quote Submitted",       # Excel "Quoted" = Model "Quote Submitted"
    "On Hold": "On Hold",
    "Open-L1": "Open - L1",            # Excel "Open-L1" = Model "Open - L1"
    "Won": "Won",
    "Lost": "Lost",
    "Regretted": "Regretted",
}

# Typo correction for Project Type
PROJECT_TYPE_CORRECTIONS = {
    "BUDGETORY": "BUDGETARY",
}


class Command(BaseCommand):
    help = "Import RFQ data from Total-RFQ.xlsx into the database"

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            default=None,
            help="Path to the Total-RFQ.xlsx file. Defaults to project root.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Parse and validate data without writing to the database.",
        )
        parser.add_argument(
            "--password",
            type=str,
            default="admin@123",
            help="Default password for newly created Sales Rep users.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        password = options["password"]

        # Resolve file path
        file_path = options["file"]
        if not file_path:
            # Try project root (two levels up from manage.py dir)
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(
                os.path.dirname(os.path.abspath(__file__))
            )))
            # Check in the project root (Backend/astra_sales -> astra_sales_local_development)
            candidates = [
                os.path.join(base_dir, "Total-RFQ.xlsx"),
                os.path.join(base_dir, "..", "Total-RFQ.xlsx"),
                os.path.join(base_dir, "..", "..", "Total-RFQ.xlsx"),
            ]
            for candidate in candidates:
                if os.path.isfile(candidate):
                    file_path = candidate
                    break

        if not file_path or not os.path.isfile(file_path):
            raise CommandError(
                "Total-RFQ.xlsx not found. Use --file to specify the path."
            )

        self.stdout.write(f"📂 Loading: {file_path}")
        self.stdout.write(f"{'🔍 DRY RUN MODE' if dry_run else '💾 LIVE MODE'}\n")

        wb = openpyxl.load_workbook(file_path, data_only=True)
        ws = wb.active
        total_rows = ws.max_row - 1  # Exclude header
        self.stdout.write(f"📊 Found {total_rows} data rows\n")

        # Counters
        stats = {
            "sbu_created": 0,
            "division_created": 0,
            "customer_created": 0,
            "rfq_type_created": 0,
            "fg_created": 0,
            "user_created": 0,
            "enquiry_created": 0,
            "enquiry_skipped": 0,
            "enquiry_errors": 0,
        }
        errors = []

        # ── Phase 1: Collect unique lookup values ─────────────
        self.stdout.write(self.style.MIGRATE_HEADING("Phase 1: Creating lookup records..."))

        sbu_set = set()
        division_set = set()
        customer_set = set()
        rfq_type_set = set()
        fg_set = set()
        sales_rep_set = set()

        for row_num in range(2, ws.max_row + 1):
            sbu_val = self._cell_str(ws, row_num, 5)
            div_val = self._cell_str(ws, row_num, 6)
            cust_val = self._cell_str(ws, row_num, 4)
            rfq_type_val = self._cell_str(ws, row_num, 11)
            fg_val = self._cell_str(ws, row_num, 12)
            rep_val = self._cell_str(ws, row_num, 7)

            if sbu_val:
                sbu_set.add(sbu_val)
            if div_val:
                division_set.add(div_val)
            if cust_val:
                customer_set.add(cust_val)
            if rfq_type_val:
                # Apply typo corrections
                rfq_type_val = PROJECT_TYPE_CORRECTIONS.get(rfq_type_val, rfq_type_val)
                rfq_type_set.add(rfq_type_val)
            if fg_val:
                fg_set.add(fg_val)
            if rep_val:
                # Normalize case for dedup (e.g. "Manjunath YK" vs "Manjunath Yk")
                sales_rep_set.add(rep_val)

        if not dry_run:
            with transaction.atomic():
                for name in sorted(sbu_set):
                    _, created = SBU.objects.get_or_create(name=name)
                    if created:
                        stats["sbu_created"] += 1

                for name in sorted(division_set):
                    _, created = Division.objects.get_or_create(name=name)
                    if created:
                        stats["division_created"] += 1

                for name in sorted(customer_set):
                    _, created = Customer.objects.get_or_create(name=name)
                    if created:
                        stats["customer_created"] += 1

                for name in sorted(rfq_type_set):
                    _, created = RFQ.objects.get_or_create(name=name)
                    if created:
                        stats["rfq_type_created"] += 1

                for name in sorted(fg_set):
                    _, created = FG.objects.get_or_create(fg_type=name)
                    if created:
                        stats["fg_created"] += 1

        self.stdout.write(f"  SBUs:          {len(sbu_set)} unique ({stats['sbu_created']} new)")
        self.stdout.write(f"  Divisions:     {len(division_set)} unique ({stats['division_created']} new)")
        self.stdout.write(f"  Customers:     {len(customer_set)} unique ({stats['customer_created']} new)")
        self.stdout.write(f"  Project Types: {len(rfq_type_set)} unique ({stats['rfq_type_created']} new)")
        self.stdout.write(f"  FG Types:      {len(fg_set)} unique ({stats['fg_created']} new)")

        # ── Phase 2: Create Sales Rep Users ───────────────────
        self.stdout.write(self.style.MIGRATE_HEADING("\nPhase 2: Creating Sales Rep users..."))

        # Normalize sales rep names (deduplicate case variants)
        normalized_reps = {}  # lowercase_name -> original_name (first seen)
        for name in sales_rep_set:
            key = name.strip().lower()
            if key not in normalized_reps:
                normalized_reps[key] = name.strip()

        if not dry_run:
            for lower_name, display_name in sorted(normalized_reps.items()):
                username = re.sub(r'\s+', '_', lower_name)
                user, created = User.objects.get_or_create(
                    username=username,
                    defaults={
                        "name": display_name,
                        "role": RoleChoices.SALES_REP,
                        "is_active": True,
                        "is_staff": False,
                    },
                )
                if created:
                    user.set_password(password)
                    user.save(update_fields=["password"])
                    stats["user_created"] += 1

        self.stdout.write(f"  Sales Reps:    {len(normalized_reps)} unique ({stats['user_created']} new)")

        # ── Phase 3: Import Enquiry Records ───────────────────
        self.stdout.write(self.style.MIGRATE_HEADING(f"\nPhase 3: Importing {total_rows} enquiry records..."))

        # Pre-fetch lookup caches for performance
        if not dry_run:
            sbu_cache = {s.name: s for s in SBU.objects.all()}
            # Division cache: exact name + case-insensitive fallback
            div_cache = {d.name: d for d in Division.objects.all()}
            div_cache_lower = {d.name.lower(): d for d in Division.objects.all()}
            cust_cache = {c.name: c for c in Customer.objects.all()}
            rfq_cache = {r.name: r for r in RFQ.objects.all()}
            fg_cache = {f.fg_type: f for f in FG.objects.all()}
            # Build user cache: map lowercase name → User object
            user_cache = {}
            for u in User.objects.filter(role=RoleChoices.SALES_REP):
                user_cache[u.name.strip().lower()] = u

            existing_projects = set(
                Enquiry.objects.values_list("project_number", flat=True)
            )

        for row_num in range(2, ws.max_row + 1):
            try:
                project_no = self._cell_str(ws, row_num, 3)
                if not project_no:
                    stats["enquiry_skipped"] += 1
                    continue

                if not dry_run and project_no in existing_projects:
                    stats["enquiry_skipped"] += 1
                    continue

                # Parse all fields
                rfq_assign_date = self._parse_date(ws.cell(row=row_num, column=2).value)
                customer_name = self._cell_str(ws, row_num, 4)
                sbu_name = self._cell_str(ws, row_num, 5)
                division_name = self._cell_str(ws, row_num, 6)
                sales_rep_name = self._cell_str(ws, row_num, 7)
                rfq_date = self._parse_date(ws.cell(row=row_num, column=8).value)
                status_raw = self._cell_str(ws, row_num, 9)
                rfq_no = self._cell_str(ws, row_num, 10) or ""
                project_type_raw = self._cell_str(ws, row_num, 11)
                fg_type_raw = self._cell_str(ws, row_num, 12)
                remarks = self._cell_str(ws, row_num, 13) or ""
                rfq_due_date = self._parse_date(ws.cell(row=row_num, column=14).value)
                rfq_due_time = self._parse_time(ws.cell(row=row_num, column=15).value)
                quote_date = self._parse_date_or_none(ws.cell(row=row_num, column=16).value)
                quote_value = self._parse_decimal(ws.cell(row=row_num, column=17).value)
                open_l1_value = self._parse_decimal(ws.cell(row=row_num, column=18).value)
                open_l1_date = self._parse_date_or_none(ws.cell(row=row_num, column=19).value)
                lost_value = self._parse_decimal(ws.cell(row=row_num, column=20).value)
                po_value = self._parse_decimal(ws.cell(row=row_num, column=21).value)

                # Map status
                status = STATUS_MAP.get(status_raw)
                if not status:
                    errors.append(f"Row {row_num}: Unknown status '{status_raw}'")
                    stats["enquiry_errors"] += 1
                    continue

                # Apply project type correction
                project_type_raw = PROJECT_TYPE_CORRECTIONS.get(
                    project_type_raw, project_type_raw
                )

                # Validate required fields
                if not all([rfq_assign_date, rfq_date, rfq_due_date, rfq_due_time]):
                    errors.append(
                        f"Row {row_num} ({project_no}): Missing required date/time fields"
                    )
                    stats["enquiry_errors"] += 1
                    continue

                if dry_run:
                    stats["enquiry_created"] += 1
                    continue

                # Resolve foreign keys
                sbu = sbu_cache.get(sbu_name)
                division = div_cache.get(division_name) or div_cache_lower.get(
                    division_name.lower() if division_name else ""
                )
                customer = cust_cache.get(customer_name)
                rfq_type = rfq_cache.get(project_type_raw)
                fg = fg_cache.get(fg_type_raw)
                sales_rep_key = sales_rep_name.strip().lower() if sales_rep_name else ""
                sales_rep = user_cache.get(sales_rep_key)

                if not all([sbu, division, customer, rfq_type, fg, sales_rep]):
                    missing = []
                    if not sbu:
                        missing.append(f"SBU='{sbu_name}'")
                    if not division:
                        missing.append(f"Division='{division_name}'")
                    if not customer:
                        missing.append(f"Customer='{customer_name}'")
                    if not rfq_type:
                        missing.append(f"RFQ Type='{project_type_raw}'")
                    if not fg:
                        missing.append(f"FG='{fg_type_raw}'")
                    if not sales_rep:
                        missing.append(f"SalesRep='{sales_rep_name}'")
                    errors.append(
                        f"Row {row_num} ({project_no}): Missing FK - {', '.join(missing)}"
                    )
                    stats["enquiry_errors"] += 1
                    continue

                # Handle remarks: "None" string → empty
                if remarks.lower() == "none":
                    remarks = ""

                # Create enquiry — bypass the model's save() validation for
                # document restrictions since we're doing a bulk import
                enquiry = Enquiry(
                    project_number=project_no,
                    project_name=project_no,  # Use Project No as project_name
                    rfq_date=rfq_date,
                    rfq_no=rfq_no,
                    customer=customer,
                    sbu=sbu,
                    division=division,
                    rfq_due_date=rfq_due_date,
                    rfq_due_time=rfq_due_time,
                    rfq_assign_date=rfq_assign_date,
                    rfq_type=rfq_type,
                    fg_type=fg,
                    sales_rep=sales_rep,
                    status=status,
                    remarks=remarks,
                    quote_date=quote_date,
                    quote_value=quote_value,
                    open_l1_value=open_l1_value,
                    open_l1_date=open_l1_date,
                    lost_value=lost_value,
                    po_value=po_value,
                )
                enquiry.save()
                existing_projects.add(project_no)
                stats["enquiry_created"] += 1

                # Progress indicator every 100 rows
                if stats["enquiry_created"] % 100 == 0:
                    self.stdout.write(f"  ... {stats['enquiry_created']} records imported")

            except Exception as e:
                project_no_display = self._cell_str(ws, row_num, 3) or f"row {row_num}"
                errors.append(f"Row {row_num} ({project_no_display}): {str(e)}")
                stats["enquiry_errors"] += 1

        # ── Phase 4: Summary Report ───────────────────────────
        self.stdout.write(self.style.MIGRATE_HEADING("\n" + "═" * 50))
        self.stdout.write(self.style.MIGRATE_HEADING("Import Summary"))
        self.stdout.write(self.style.MIGRATE_HEADING("═" * 50))
        self.stdout.write(f"  SBUs created:          {stats['sbu_created']}")
        self.stdout.write(f"  Divisions created:     {stats['division_created']}")
        self.stdout.write(f"  Customers created:     {stats['customer_created']}")
        self.stdout.write(f"  Project Types created: {stats['rfq_type_created']}")
        self.stdout.write(f"  FG Types created:      {stats['fg_created']}")
        self.stdout.write(f"  Sales Reps created:    {stats['user_created']}")
        self.stdout.write(f"  Enquiries created:     {stats['enquiry_created']}")
        self.stdout.write(f"  Enquiries skipped:     {stats['enquiry_skipped']}")
        self.stdout.write(f"  Enquiries with errors: {stats['enquiry_errors']}")

        if errors:
            self.stdout.write(self.style.WARNING(f"\n⚠️  {len(errors)} error(s):"))
            for err in errors[:20]:
                self.stdout.write(self.style.WARNING(f"  • {err}"))
            if len(errors) > 20:
                self.stdout.write(
                    self.style.WARNING(f"  ... and {len(errors) - 20} more")
                )

        if stats["enquiry_errors"] == 0 and stats["enquiry_created"] > 0:
            self.stdout.write(self.style.SUCCESS(
                f"\n✅ Successfully imported {stats['enquiry_created']} enquiries!"
            ))
        elif dry_run:
            self.stdout.write(self.style.SUCCESS(
                f"\n✅ Dry run complete. {stats['enquiry_created']} records would be imported."
            ))

        wb.close()

    # ── Helper Methods ────────────────────────────────────────

    def _cell_str(self, ws, row, col):
        """Get cell value as a stripped string, or None."""
        val = ws.cell(row=row, column=col).value
        if val is None:
            return None
        return str(val).strip()

    def _parse_date(self, value):
        """Parse a date value from Excel. Returns a date object or None."""
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        val_str = str(value).strip()
        if val_str in ("-", "", "None"):
            return None
        # Try DD-MM-YYYY
        try:
            return datetime.strptime(val_str, "%d-%m-%Y").date()
        except ValueError:
            pass
        # Try YYYY-MM-DD
        try:
            return datetime.strptime(val_str, "%Y-%m-%d").date()
        except ValueError:
            pass
        # Try ISO format
        try:
            return datetime.fromisoformat(val_str).date()
        except (ValueError, TypeError):
            pass
        return None

    def _parse_date_or_none(self, value):
        """Parse date, treating '-' and 'None' as None."""
        if value is None:
            return None
        val_str = str(value).strip()
        if val_str in ("-", "", "None"):
            return None
        return self._parse_date(value)

    def _parse_time(self, value):
        """Parse a time value (e.g. '10:00 AM', '05:00 PM'). Returns time object."""
        if value is None:
            return None
        if isinstance(value, time):
            return value
        if isinstance(value, datetime):
            return value.time()
        val_str = str(value).strip()
        if val_str in ("-", "", "None"):
            return None
        # Try HH:MM AM/PM
        try:
            return datetime.strptime(val_str, "%I:%M %p").time()
        except ValueError:
            pass
        # Try HH:MM (24h)
        try:
            return datetime.strptime(val_str, "%H:%M").time()
        except ValueError:
            pass
        # Try HH:MM:SS
        try:
            return datetime.strptime(val_str, "%H:%M:%S").time()
        except ValueError:
            pass
        return None

    def _parse_decimal(self, value):
        """Parse a decimal value. Returns Decimal or None."""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            if value == 0:
                return None
            return Decimal(str(value)).quantize(Decimal("0.01"))
        val_str = str(value).strip()
        if val_str in ("-", "", "None"):
            return None
        # Remove any whitespace within the number
        val_str = val_str.replace(" ", "").replace(",", "")
        try:
            dec = Decimal(val_str)
            if dec == 0:
                return None
            return dec.quantize(Decimal("0.01"))
        except InvalidOperation:
            return None
