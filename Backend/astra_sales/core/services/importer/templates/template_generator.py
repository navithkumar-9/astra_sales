import csv
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


TEMPLATE_DEFINITIONS = {
    "enquiries": {
        "title": "Enquiries_Import_Template",
        "headers": [
            "Project Name",
            "RFQ No",
            "Customer Name",
            "SBU",
            "Division",
            "RFQ Type",
            "Status",
            "RFQ Date",
            "RFQ Due Date",
            "Sales Rep Username",
            "Quote Date",
            "Quote Value ($)",
            "Open-L1 Date",
            "Open-L1 Value ($)",
            "PO No",
            "PO Receipt Date",
            "PO Value ($)",
            "FG Part No",
            "FG Description",
            "FG Quantity",
            "Remarks",
        ],
        "hints": [
            "Required: Project title",
            "Required: RFQ / Enquiry reference",
            "Required: Customer name (e.g. Acme Corp)",
            "Optional: Strategic Business Unit (e.g. SBU 1)",
            "Optional: Division (e.g. Aerospace)",
            "Optional: e.g. BUDGETARY, FIRM",
            "Optional: Pending with Sales / Sales to Quote / Quote Submitted / Won / Lost",
            "Optional: YYYY-MM-DD",
            "Optional: YYYY-MM-DD",
            "Optional: Valid sales rep username (leave blank to self-assign)",
            "Optional: YYYY-MM-DD",
            "Optional: Numbers only (e.g. 15000.00)",
            "Optional: YYYY-MM-DD",
            "Optional: Numbers only",
            "Optional: Purchase order number",
            "Optional: YYYY-MM-DD",
            "Optional: Numbers only",
            "Optional: Part number / code",
            "Optional: Item description",
            "Optional: Integer quantity (e.g. 50)",
            "Optional: Internal remarks",
        ],
        "samples": [
            [
                "Subsea Valve Assemblies",
                "RFQ-2026-001",
                "Bharat Electronics Limited-Bangalore",
                "DEFENCE",
                "BANGALORE",
                "FIRM",
                "Pending with Sales",
                "2026-10-01",
                "2026-10-15",
                "salesrep",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "PART-A100",
                "Precision Titanium Valve 2-inch",
                "25",
                "Initial inquiry from Bangalore division",
            ],
            [
                "Radar Housing Components",
                "RFQ-2026-002",
                "Centum Electronics Limited",
                "AEROSPACE",
                "CHENNAI",
                "BUDGETARY",
                "Quote Submitted",
                "2026-09-20",
                "2026-10-05",
                "salesrep",
                "2026-09-28",
                "45000.00",
                "",
                "",
                "",
                "",
                "",
                "RAD-9002",
                "CNC Milled Sensor Housing",
                "10",
                "Client requested budgetary quote",
            ],
        ],
    },
    "users": {
        "title": "Team_Members_Import_Template",
        "headers": [
            "Username",
            "Full Name",
            "Role",
            "Password",
            "Is Active",
        ],
        "hints": [
            "Required: Unique username (letters, numbers, underscores)",
            "Required: Display name (e.g. Jane Doe)",
            "Required: Choose one: SUPERADMIN, ADMIN, RFQ_TRACKER, SALES_REP",
            "Optional: Minimum 6 characters (defaults to admin@123 if blank)",
            "Optional: True or False (defaults to True)",
        ],
        "samples": [
            [
                "john_doe",
                "John Doe",
                "SALES_REP",
                "admin@123",
                "True",
            ],
            [
                "sarah_connor",
                "Sarah Connor",
                "RFQ_TRACKER",
                "admin@123",
                "True",
            ],
            [
                "alex_admin",
                "Alex Smith",
                "ADMIN",
                "admin@123",
                "True",
            ],
        ],
    },
    "customers": {
        "title": "Customers_Import_Template",
        "headers": ["Customer Name"],
        "hints": ["Required: Unique Customer / Company Name"],
        "samples": [
            ["Bharat Electronics Limited-Bangalore"],
            ["Centum Electronics Limited"],
            ["Tata Advanced Systems"],
        ],
    },
    "sbus": {
        "title": "SBUs_Import_Template",
        "headers": ["SBU Name"],
        "hints": ["Required: Strategic Business Unit Name"],
        "samples": [
            ["DEFENCE"],
            ["AEROSPACE"],
            ["COMMERCIAL"],
        ],
    },
    "divisions": {
        "title": "Divisions_Import_Template",
        "headers": ["Division Name"],
        "hints": ["Required: Division or Regional Branch Name"],
        "samples": [
            ["BANGALORE"],
            ["CHENNAI"],
            ["HYDERABAD"],
        ],
    },
    "fgs": {
        "title": "Finished_Goods_Import_Template",
        "headers": ["FG Type"],
        "hints": ["Required: Finished Goods Classification Type"],
        "samples": [
            ["MACHINED PARTS"],
            ["SHEET METAL"],
            ["WIRE HARNESS"],
        ],
    },
    "rfqs": {
        "title": "RFQ_Types_Import_Template",
        "headers": ["RFQ Type"],
        "hints": ["Required: RFQ Category Type"],
        "samples": [
            ["FIRM"],
            ["BUDGETARY"],
            ["REPEAT"],
        ],
    },
}


class TemplateGenerator:
    """
    Generates non-technical friendly CSV and Excel sample template spreadsheets.
    Includes explicit column titles, user guidance hint rows, and realistic sample data.
    """

    @classmethod
    def generate_csv(cls, entity_type: str) -> str:
        entity = TEMPLATE_DEFINITIONS.get(entity_type)
        if not entity:
            raise ValueError(f"Unknown entity type: {entity_type}")

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(entity["headers"])
        writer.writerow(entity["hints"])
        for sample in entity["samples"]:
            writer.writerow(sample)
        return output.getvalue()

    @classmethod
    def generate_excel(cls, entity_type: str) -> io.BytesIO:
        entity = TEMPLATE_DEFINITIONS.get(entity_type)
        if not entity:
            raise ValueError(f"Unknown entity type: {entity_type}")

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = entity.get("title", "Import Template")[:31]

        # Colors & Styles
        header_fill = PatternFill(start_color="9A55FF", end_color="9A55FF", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        
        hint_fill = PatternFill(start_color="F5EFFF", end_color="F5EFFF", fill_type="solid")
        hint_font = Font(name="Calibri", size=9, italic=True, color="6B46C1")
        
        sample_font = Font(name="Calibri", size=10, color="2D3748")
        
        thin_border = Border(
            left=Side(style="thin", color="E2E8F0"),
            right=Side(style="thin", color="E2E8F0"),
            top=Side(style="thin", color="E2E8F0"),
            bottom=Side(style="thin", color="E2E8F0"),
        )

        # 1. Header row
        ws.append(entity["headers"])
        for col_idx in range(1, len(entity["headers"]) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = thin_border
        ws.row_dimensions[1].height = 28

        # 2. Hints row
        ws.append(entity["hints"])
        for col_idx in range(1, len(entity["hints"]) + 1):
            cell = ws.cell(row=2, column=col_idx)
            cell.fill = hint_fill
            cell.font = hint_font
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            cell.border = thin_border
        ws.row_dimensions[2].height = 24

        # 3. Sample rows
        for sample in entity["samples"]:
            ws.append(sample)
            row_idx = ws.max_row
            for col_idx in range(1, len(sample) + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.font = sample_font
                cell.alignment = Alignment(horizontal="left", vertical="center")
                cell.border = thin_border
            ws.row_dimensions[row_idx].height = 20

        # Auto-adjust column widths
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val_str = str(cell.value or "")
                if len(val_str) > max_len:
                    max_len = len(val_str)
            ws.column_dimensions[col_letter].width = max(min(max_len + 4, 38), 16)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output
