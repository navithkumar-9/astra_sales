import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from typing import Tuple, Dict, Any, Optional
from core.models.enquiry import Enquiry
from core.services.importer.contracts.base_validator import BaseValidator


def parse_date_flexible(val: Any) -> Optional[date]:
    """Parses dates in formats: YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY, YYYY/MM/DD."""
    if not val:
        return None
    if isinstance(val, (datetime, date)):
        return val.date() if isinstance(val, datetime) else val

    s = str(val).strip()
    if not s or s.lower() in ("none", "null", "-", "na", "n/a"):
        return None

    # Common formats
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%d.%m.%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Invalid date format '{s}'. Expected YYYY-MM-DD or DD-MM-YYYY.")


def parse_decimal_safe(val: Any) -> Optional[Decimal]:
    """Parses numeric values, strips commas and currency symbols."""
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in ("none", "null", "-", "na", "n/a"):
        return None
    # Remove $, commas, spaces
    cleaned = re.sub(r"[\$,\s]", "", s)
    try:
        d = Decimal(cleaned)
        if d < 0:
            raise ValueError(f"Value cannot be negative: '{s}'")
        return d
    except InvalidOperation:
        raise ValueError(f"Invalid numeric value: '{s}'")


def parse_int_safe(val: Any, default: int = 1) -> int:
    if val is None:
        return default
    s = str(val).strip()
    if not s:
        return default
    try:
        return max(int(float(s)), 1)
    except (ValueError, TypeError):
        return default


STATUS_SYNONYMS = {
    "quoted": "Quote Submitted",
    "quote submitted": "Quote Submitted",
    "open l1": "Open - L1",
    "open-l1": "Open - L1",
    "l1": "Open - L1",
    "hold": "On Hold",
    "on hold": "On Hold",
    "pending with sales": "Pending with Sales",
    "pending sales": "Pending with Sales",
    "pending with engg": "Pending with Engg",
    "pending engg": "Pending with Engg",
    "pending with costing": "Pending with Costing",
    "pending costing": "Pending with Costing",
    "sales to quote": "Sales to Quote",
    "won": "Won",
    "lost": "Lost",
    "regretted": "Regretted",
}


class EnquiryValidator(BaseValidator):
    """
    Validates and normalizes enquiry row data from import files.
    """

    VALID_STATUSES = set(choice[0] for choice in Enquiry.StatusChoices.choices)

    def validate_row(self, row_data: Dict[str, Any], row_num: int) -> Tuple[bool, Dict[str, Any], Optional[str]]:
        try:
            # 1. Project Name (Required)
            project_name = (
                row_data.get("project_name")
                or row_data.get("project")
                or row_data.get("project_title")
            )
            if not project_name:
                return False, {}, f"Row {row_num}: 'Project Name' is required."

            # 2. Customer Name (Required)
            customer_name = (
                row_data.get("customer_name")
                or row_data.get("customer")
                or row_data.get("rfq_customer_name")
            )
            if not customer_name:
                return False, {}, f"Row {row_num}: 'Customer Name' is required."

            # 3. RFQ No
            rfq_no = (
                row_data.get("rfq_no")
                or row_data.get("rfq_number")
                or row_data.get("rfq")
                or f"RFQ-{project_name[:10]}"
            )

            # 4. Status
            raw_status = str(row_data.get("status") or "Pending with Sales").strip()
            norm_status = STATUS_SYNONYMS.get(raw_status.lower(), raw_status)
            if norm_status not in self.VALID_STATUSES:
                norm_status = "Pending with Sales"

            # 5. Dates
            rfq_date = parse_date_flexible(row_data.get("rfq_date") or row_data.get("date")) or date.today()
            rfq_due_date = parse_date_flexible(row_data.get("rfq_due_date") or row_data.get("due_date"))
            quote_date = parse_date_flexible(row_data.get("quote_date"))
            open_l1_date = parse_date_flexible(row_data.get("open_l1_date") or row_data.get("openl1_date"))
            po_receipt_date = parse_date_flexible(row_data.get("po_receipt_date") or row_data.get("po_date"))

            # 6. Values
            quote_value = parse_decimal_safe(row_data.get("quote_value") or row_data.get("quote_value_"))
            open_l1_value = parse_decimal_safe(row_data.get("open_l1_value") or row_data.get("openl1_value"))
            po_value = parse_decimal_safe(row_data.get("po_value"))
            lost_value = parse_decimal_safe(row_data.get("lost_value"))

            # 7. Lookups
            sbu_name = row_data.get("sbu") or row_data.get("sbu_name")
            division_name = row_data.get("division") or row_data.get("division_name")
            rfq_type_name = row_data.get("rfq_type") or row_data.get("type")

            # 8. Sales Rep
            sales_rep_uname = row_data.get("sales_rep_username") or row_data.get("sales_rep") or row_data.get("salesrep")

            # 9. Line Item (FG detail)
            fg_part_no = row_data.get("fg_part_no") or row_data.get("part_no") or row_data.get("fg_part")
            fg_desc = row_data.get("fg_description") or row_data.get("description")
            fg_qty = parse_int_safe(row_data.get("fg_quantity") or row_data.get("qty") or row_data.get("quantity"))

            cleaned = {
                "project_name": str(project_name).strip(),
                "rfq_no": str(rfq_no).strip(),
                "customer_name": str(customer_name).strip(),
                "sbu_name": str(sbu_name).strip() if sbu_name else None,
                "division_name": str(division_name).strip() if division_name else None,
                "rfq_type_name": str(rfq_type_name).strip() if rfq_type_name else None,
                "status": norm_status,
                "rfq_date": rfq_date,
                "rfq_due_date": rfq_due_date,
                "quote_date": quote_date,
                "quote_value": quote_value,
                "open_l1_date": open_l1_date,
                "open_l1_value": open_l1_value,
                "po_no": str(row_data.get("po_no") or "").strip(),
                "po_receipt_date": po_receipt_date,
                "po_value": po_value,
                "lost_value": lost_value,
                "remarks": str(row_data.get("remarks") or "").strip(),
                "sales_rep_username": str(sales_rep_uname).strip() if sales_rep_uname else None,
                "fg_part_no": str(fg_part_no).strip() if fg_part_no else None,
                "fg_desc": str(fg_desc).strip() if fg_desc else None,
                "fg_qty": fg_qty,
            }
            return True, cleaned, None
        except Exception as e:
            return False, {}, f"Row {row_num}: {str(e)}"
