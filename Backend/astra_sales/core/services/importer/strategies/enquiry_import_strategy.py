import re
from datetime import time, timedelta
from typing import Dict, Any, List
from django.db import transaction
from django.utils import timezone
from core.models.enquiry import Enquiry, EnquiryFGDetail
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.fg import FG
from core.models.rfq import RFQ
from core.models.user import User, RoleChoices
from core.models.import_job import ImportJob
from core.services.importer.contracts.base_import_strategy import BaseImportStrategy
from core.services.cache_service import CacheService


class EnquiryImportStrategy(BaseImportStrategy):
    """
    High-performance batch importer for Enquiries.
    - Pre-fetches all lookup tables into memory caches for O(1) lookups.
    - Atomically allocates sequential project numbers.
    - Bulk inserts Enquiries and EnquiryFGDetails in atomic transactions.
    - Enforces role scoping for SALES_REP users.
    """

    def __init__(self):
        self.customers_cache = {}
        self.sbus_cache = {}
        self.divisions_cache = {}
        self.rfq_types_cache = {}
        self.fgs_cache = {}
        self.users_cache = {}

    def prepare(self, job: ImportJob) -> None:
        """Pre-load master tables into in-memory dictionaries."""
        self.customers_cache = {c.name.strip().lower(): c for c in Customer.objects.all()}
        self.sbus_cache = {s.name.strip().lower(): s for s in SBU.objects.all()}
        self.divisions_cache = {d.name.strip().lower(): d for d in Division.objects.all()}
        self.rfq_types_cache = {r.name.strip().lower(): r for r in RFQ.objects.all()}
        self.fgs_cache = {f.fg_type.strip().lower(): f for f in FG.objects.all()}
        self.users_cache = {u.username.strip().lower(): u for u in User.objects.filter(is_active=True)}

    def _get_or_create_customer(self, name: str) -> Customer:
        key = name.strip().lower()
        if key in self.customers_cache:
            return self.customers_cache[key]
        cust, _ = Customer.objects.get_or_create(name=name.strip())
        self.customers_cache[key] = cust
        return cust

    def _get_or_create_sbu(self, name: str) -> SBU:
        key = name.strip().lower()
        if key in self.sbus_cache:
            return self.sbus_cache[key]
        sbu, _ = SBU.objects.get_or_create(name=name.strip())
        self.sbus_cache[key] = sbu
        return sbu

    def _get_or_create_division(self, name: str) -> Division:
        key = name.strip().lower()
        if key in self.divisions_cache:
            return self.divisions_cache[key]
        div, _ = Division.objects.get_or_create(name=name.strip())
        self.divisions_cache[key] = div
        return div

    def _get_or_create_rfq(self, name: str) -> RFQ:
        key = name.strip().lower()
        if key in self.rfq_types_cache:
            return self.rfq_types_cache[key]
        rfq, _ = RFQ.objects.get_or_create(name=name.strip())
        self.rfq_types_cache[key] = rfq
        return rfq

    def _get_or_create_fg(self, name: str) -> FG:
        key = name.strip().lower()
        if key in self.fgs_cache:
            return self.fgs_cache[key]
        fg, _ = FG.objects.get_or_create(fg_type=name.strip())
        self.fgs_cache[key] = fg
        return fg

    @transaction.atomic
    def process_batch(self, batch: List[Dict[str, Any]], job: ImportJob) -> Dict[str, Any]:
        """
        Takes a list of items: [{"row_number": int, "data": dict}]
        Inserts them atomically using bulk_create.
        """
        success_count = 0
        error_count = 0
        errors = []

        if not batch:
            return {"success_count": 0, "error_count": 0, "errors": []}

        # 1. Determine next batch of project numbers atomically
        # Lock latest enquiry row to serialize sequence generation
        last_enquiry = (
            Enquiry.objects.select_for_update()
            .order_by("-id")
            .first()
        )
        current_max_seq = 0
        if last_enquiry and last_enquiry.project_number:
            matches = re.findall(r"\d+", str(last_enquiry.project_number))
            if matches:
                current_max_seq = int(matches[-1])

        # Check total count and default 4000 as fallback floor
        total_enquiries = Enquiry.objects.count()
        current_seq = max(current_max_seq, total_enquiries, 4000)

        enquiries_to_create = []
        line_items_data = []  # list of (enquiry_index, fg_data)

        is_sales_rep_upload = job.user.role == RoleChoices.SALES_REP

        for item in batch:
            row_num = item["row_number"]
            row = item["data"]

            try:
                # Resolve Customer (Required)
                customer = self._get_or_create_customer(row.get("customer_name") or "Unknown Customer")

                # Resolve SBU
                sbu = self._get_or_create_sbu(row.get("sbu_name") or "GENERAL SBU")

                # Resolve Division
                division = self._get_or_create_division(row.get("division_name") or "GENERAL DIVISION")

                # Resolve RFQ Type
                rfq_type = self._get_or_create_rfq(row.get("rfq_type_name") or "FIRM")

                # Resolve FG Type
                fg_type = self._get_or_create_fg(row.get("fg_type_name") or "GENERAL FG")

                # Required Dates & Times
                rfq_date = row.get("rfq_date") or timezone.now().date()
                rfq_due_date = row.get("rfq_due_date") or (rfq_date + timedelta(days=7))
                rfq_due_time = time(17, 0)
                rfq_assign_date = rfq_date

                # Resolve Sales Rep
                if is_sales_rep_upload:
                    sales_rep = job.user
                else:
                    rep_uname = row.get("sales_rep_username")
                    if rep_uname and str(rep_uname).strip().lower() in self.users_cache:
                        sales_rep = self.users_cache[str(rep_uname).strip().lower()]
                    else:
                        sales_rep = job.user

                # Resolve Project Number - user-supplied or auto-generated
                user_project_number = row.get("project_number")
                if user_project_number and str(user_project_number).strip():
                    project_number = str(user_project_number).strip()
                    if (
                        Enquiry.objects.filter(project_number=project_number).exists()
                        or any(e.project_number == project_number for e in enquiries_to_create)
                    ):
                        raise ValueError(f"Project Number '{project_number}' already exists.")
                    matches = re.findall(r"\d+", project_number)
                    if matches:
                        current_seq = max(current_seq, int(matches[-1]))
                else:
                    current_seq += 1
                    while (
                        Enquiry.objects.filter(project_number=f"TISPL-{current_seq}").exists()
                        or any(e.project_number == f"TISPL-{current_seq}" for e in enquiries_to_create)
                    ):
                        current_seq += 1
                    project_number = f"TISPL-{current_seq}"

                enq = Enquiry(
                    project_number=project_number,
                    project_name=row.get("project_name") or f"Project-{current_seq}",
                    rfq_no=row.get("rfq_no") or f"RFQ-{current_seq}",
                    customer=customer,
                    sbu=sbu,
                    division=division,
                    rfq_type=rfq_type,
                    fg_type=fg_type,
                    status=row.get("status") or "Pending with Engg",
                    rfq_date=rfq_date,
                    rfq_due_date=rfq_due_date,
                    rfq_due_time=rfq_due_time,
                    rfq_assign_date=rfq_assign_date,
                    sales_rep=sales_rep,
                    # Engineering Estimation Details
                    ed_of_engg=row.get("ed_of_engg"),
                    actual_date_of_engg=row.get("actual_date_of_engg"),
                    engg_remarks=row.get("engg_remarks") or "",
                    # Costing Estimation Details
                    ed_of_costing=row.get("ed_of_costing"),
                    actual_date_of_costing=row.get("actual_date_of_costing"),
                    costing_remarks=row.get("costing_remarks") or "",
                    # Sales Estimation Details
                    ed_of_sales=row.get("ed_of_sales"),
                    actual_date_of_sales=row.get("actual_date_of_sales"),
                    sales_remarks=row.get("sales_remarks") or "",
                    # Quote & PO Tracking
                    quote_date=row.get("quote_date"),
                    quote_value=row.get("quote_value"),
                    open_l1_date=row.get("open_l1_date"),
                    open_l1_value=row.get("open_l1_value"),
                    po_no=row.get("po_no") or "",
                    po_receipt_date=row.get("po_receipt_date"),
                    po_value=row.get("po_value"),
                    lost_value=row.get("lost_value"),
                    remarks=row.get("remarks") or "",
                )
                enquiry_index = len(enquiries_to_create)
                enquiries_to_create.append(enq)

                # Line item
                if row.get("fg_part_no") or row.get("fg_desc"):
                    line_items_data.append((
                        enquiry_index,
                        {
                            "part_no": row.get("fg_part_no") or "PART-01",
                            "desc": row.get("fg_desc") or "",
                            "qty": row.get("fg_qty", 1),
                        }
                    ))

            except Exception as e:
                error_count += 1
                errors.append({
                    "row": row_num,
                    "error": str(e),
                    "data": row,
                })

        # 2. Bulk insert enquiries
        if enquiries_to_create:
            Enquiry.objects.bulk_create(enquiries_to_create)
            success_count += len(enquiries_to_create)

            # 3. Bulk insert line items
            if line_items_data:
                # On MySQL and backends without RETURNING support, bulk_create does not
                # populate PKs on returned model instances. We resolve the IDs by unique project_number.
                project_numbers = [e.project_number for e in enquiries_to_create]
                enquiry_id_map = dict(
                    Enquiry.objects.filter(project_number__in=project_numbers).values_list("project_number", "id")
                )

                fg_objects = []
                for enq_idx, fg_info in line_items_data:
                    proj_num = enquiries_to_create[enq_idx].project_number
                    enquiry_id = enquiry_id_map.get(proj_num)
                    if enquiry_id:
                        fg_objects.append(
                            EnquiryFGDetail(
                                enquiry_id=enquiry_id,
                                fg_part_no=fg_info["part_no"],
                                description=fg_info["desc"],
                                qty=fg_info["qty"],
                            )
                        )
                if fg_objects:
                    EnquiryFGDetail.objects.bulk_create(fg_objects)

        return {
            "success_count": success_count,
            "error_count": error_count,
            "errors": errors,
        }

    def finalize(self, job: ImportJob) -> None:
        """Invalidate enquiries cache after commit."""
        CacheService.invalidate_enquiry_dependencies()
