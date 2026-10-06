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
    "quote regretted": "Quote Regretted",
    "budgetary quote": "Budgetary Quote",
    "budgetary": "Budgetary Quote",
}


class EnquiryValidator(BaseValidator):
    """
    Validates and normalizes enquiry row data from import files.
    Enforces stage-dependency rules across Engineering, Costing, Sales, and Quote & PO Tracking.
    """

    VALID_STATUSES = set(choice[0] for choice in Enquiry.StatusChoices.choices)

    def validate_row(self, row_data: Dict[str, Any], row_num: int) -> Tuple[bool, Dict[str, Any], Optional[str]]:
        try:
            # 0. Project Number (Optional)
            project_number = (
                row_data.get("project_number")
                or row_data.get("project_no")
                or row_data.get("project_num")
                or row_data.get("project_id")
            )
            if project_number is not None:
                if isinstance(project_number, float) and project_number.is_integer():
                    project_number = str(int(project_number))
                else:
                    project_number = str(project_number).strip()
                if project_number.lower() in ("none", "null", "-", "na", "n/a", ""):
                    project_number = None
                elif len(project_number) > 50:
                    return False, {}, f"Row {row_num}: 'Project Number' exceeds maximum length of 50 characters."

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
            raw_status = str(row_data.get("status") or "Pending with Engg").strip()
            norm_status = STATUS_SYNONYMS.get(raw_status.lower(), raw_status)
            if norm_status not in self.VALID_STATUSES:
                norm_status = "Pending with Engg"

            # 5. Core RFQ Dates
            rfq_date = parse_date_flexible(row_data.get("rfq_date") or row_data.get("date")) or date.today()
            rfq_due_date = parse_date_flexible(row_data.get("rfq_due_date") or row_data.get("due_date"))

            # 6. Engineering Estimation Details
            ed_of_engg = parse_date_flexible(
                row_data.get("expected_date_of_engineering")
                or row_data.get("ed_of_engineering")
                or row_data.get("ed_of_engg")
                or row_data.get("expected_engineering_date")
            )
            actual_date_of_engg = parse_date_flexible(
                row_data.get("actual_date_of_engineering")
                or row_data.get("actual_date_of_engg")
                or row_data.get("actual_engineering_date")
            )
            engg_remarks = str(
                row_data.get("engineering_remarks")
                or row_data.get("engg_remarks")
                or ""
            ).strip()

            # 7. Costing Estimation Details
            ed_of_costing = parse_date_flexible(
                row_data.get("expected_date_of_costing")
                or row_data.get("ed_of_costing")
                or row_data.get("expected_costing_date")
            )
            actual_date_of_costing = parse_date_flexible(
                row_data.get("actual_date_of_costing")
                or row_data.get("actual_costing_date")
            )
            costing_remarks = str(
                row_data.get("costing_remarks")
                or ""
            ).strip()

            # 8. Sales Estimation Details
            ed_of_sales = parse_date_flexible(
                row_data.get("expected_date_of_sales")
                or row_data.get("ed_of_sales")
                or row_data.get("expected_sales_date")
            )
            actual_date_of_sales = parse_date_flexible(
                row_data.get("actual_date_of_sales")
                or row_data.get("actual_sales_date")
            )
            sales_remarks = str(
                row_data.get("sales_remarks")
                or row_data.get("sales_team_remarks")
                or ""
            ).strip()

            # 9. Quote & PO Tracking Dates & Values
            quote_date = parse_date_flexible(row_data.get("quote_date"))
            open_l1_date = parse_date_flexible(row_data.get("open_l1_date") or row_data.get("openl1_date"))
            po_receipt_date = parse_date_flexible(row_data.get("po_receipt_date") or row_data.get("po_date"))

            quote_value = parse_decimal_safe(row_data.get("quote_value") or row_data.get("quote_value_"))
            open_l1_value = parse_decimal_safe(
                row_data.get("open_l1_value")
                or row_data.get("openl1_value")
                or row_data.get("open_l1_value_")
                or row_data.get("openl1_value_")
            )
            po_value = parse_decimal_safe(row_data.get("po_value") or row_data.get("po_value_"))
            lost_value = parse_decimal_safe(row_data.get("lost_value") or row_data.get("lost_value_"))
            po_no = str(row_data.get("po_no") or "").strip()

            # 10. Stage-Dependency Validation Rules
            # Rule 1: Without Engineering details, cannot proceed to Costing details or 'Pending with Costing'
            if norm_status == "Pending with Costing" or ed_of_costing or actual_date_of_costing:
                if not ed_of_engg or not actual_date_of_engg:
                    return False, {}, (
                        f"Row {row_num}: Cannot proceed to Costing Estimation Details or 'Pending with Costing' "
                        f"without Engineering Estimation Details ('Expected Date of Engineering' and 'Actual Date of Engineering' are required)."
                    )

            # Rule 2: If record is in 'Pending with Sales', BOTH Engineering and Costing dates are required
            if norm_status == "Pending with Sales":
                if not ed_of_engg or not actual_date_of_engg:
                    return False, {}, (
                        f"Row {row_num}: For status 'Pending with Sales', both Engineering dates "
                        f"('Expected Date of Engineering' and 'Actual Date of Engineering') are required."
                    )
                if not ed_of_costing or not actual_date_of_costing:
                    return False, {}, (
                        f"Row {row_num}: For status 'Pending with Sales', both Costing dates "
                        f"('Expected Date of Costing' and 'Actual Date of Costing') are required."
                    )

            # Rule 3: If record is in 'Sales to Quote', Engineering, Costing, and Sales dates are required
            if norm_status == "Sales to Quote":
                if not ed_of_engg or not actual_date_of_engg:
                    return False, {}, (
                        f"Row {row_num}: For status 'Sales to Quote', Engineering dates "
                        f"('Expected Date of Engineering' and 'Actual Date of Engineering') are required."
                    )
                if not ed_of_costing or not actual_date_of_costing:
                    return False, {}, (
                        f"Row {row_num}: For status 'Sales to Quote', Costing dates "
                        f"('Expected Date of Costing' and 'Actual Date of Costing') are required."
                    )
                if not ed_of_sales or not actual_date_of_sales:
                    return False, {}, (
                        f"Row {row_num}: For status 'Sales to Quote', Sales dates "
                        f"('Expected Date of Sales' and 'Actual Date of Sales') are required."
                    )

            # Rule 4: If status is 'Quote Submitted', 'Budgetary Quote', or downstream pipeline stages, Quote & PO Tracking is required
            if norm_status in ("Quote Submitted", "Budgetary Quote", "Open - L1", "Won", "Lost"):
                if not ed_of_engg or not actual_date_of_engg:
                    return False, {}, (
                        f"Row {row_num}: For status '{norm_status}', Engineering dates "
                        f"('Expected Date of Engineering' and 'Actual Date of Engineering') are required."
                    )
                if not ed_of_costing or not actual_date_of_costing:
                    return False, {}, (
                        f"Row {row_num}: For status '{norm_status}', Costing dates "
                        f"('Expected Date of Costing' and 'Actual Date of Costing') are required."
                    )
                if not ed_of_sales or not actual_date_of_sales:
                    return False, {}, (
                        f"Row {row_num}: For status '{norm_status}', Sales dates "
                        f"('Expected Date of Sales' and 'Actual Date of Sales') are required."
                    )
                if not quote_date or quote_value is None:
                    return False, {}, (
                        f"Row {row_num}: For status '{norm_status}', Quote & PO Tracking details "
                        f"('Quote Date' and 'Quote Value') are required."
                    )

            # Rule 5: If status is 'Won', PO details in Quote & PO Tracking are required
            if norm_status == "Won":
                if not po_no or not po_receipt_date or po_value is None:
                    return False, {}, (
                        f"Row {row_num}: For status 'Won', Purchase Order details "
                        f"('PO No', 'PO Receipt Date', and 'PO Value') are required in Quote & PO Tracking."
                    )

            # 11. Lookups
            sbu_name = row_data.get("sbu") or row_data.get("sbu_name")
            division_name = row_data.get("division") or row_data.get("division_name")
            rfq_type_name = row_data.get("rfq_type") or row_data.get("type")

            # 12. Sales Rep
            sales_rep_uname = row_data.get("sales_rep_username") or row_data.get("sales_rep") or row_data.get("salesrep")

            # 13. Line Item (FG detail)
            fg_part_no = row_data.get("fg_part_no") or row_data.get("part_no") or row_data.get("fg_part")
            fg_desc = row_data.get("fg_description") or row_data.get("description")
            fg_qty = parse_int_safe(row_data.get("fg_quantity") or row_data.get("qty") or row_data.get("quantity"))

            cleaned = {
                "project_number": project_number,
                "project_name": str(project_name).strip(),
                "rfq_no": str(rfq_no).strip(),
                "customer_name": str(customer_name).strip(),
                "sbu_name": str(sbu_name).strip() if sbu_name else None,
                "division_name": str(division_name).strip() if division_name else None,
                "rfq_type_name": str(rfq_type_name).strip() if rfq_type_name else None,
                "status": norm_status,
                "rfq_date": rfq_date,
                "rfq_due_date": rfq_due_date,
                "sales_rep_username": str(sales_rep_uname).strip() if sales_rep_uname else None,
                # Engineering Estimation Details
                "ed_of_engg": ed_of_engg,
                "actual_date_of_engg": actual_date_of_engg,
                "engg_remarks": engg_remarks,
                # Costing Estimation Details
                "ed_of_costing": ed_of_costing,
                "actual_date_of_costing": actual_date_of_costing,
                "costing_remarks": costing_remarks,
                # Sales Estimation Details
                "ed_of_sales": ed_of_sales,
                "actual_date_of_sales": actual_date_of_sales,
                "sales_remarks": sales_remarks,
                # Quote & PO Tracking
                "quote_date": quote_date,
                "quote_value": quote_value,
                "open_l1_date": open_l1_date,
                "open_l1_value": open_l1_value,
                "po_no": po_no,
                "po_receipt_date": po_receipt_date,
                "po_value": po_value,
                "lost_value": lost_value,
                # Line Items & Overall Remarks
                "fg_part_no": str(fg_part_no).strip() if fg_part_no else None,
                "fg_desc": str(fg_desc).strip() if fg_desc else None,
                "fg_qty": fg_qty,
                "remarks": str(row_data.get("remarks") or "").strip(),
            }
            return True, cleaned, None
        except Exception as e:
            return False, {}, f"Row {row_num}: {str(e)}"
