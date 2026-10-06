import csv
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


TEMPLATE_DEFINITIONS = {
    "enquiries": {
        "title": "Enquiries_Import_Template",
        "headers": [
            "Project Number",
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
            # Engineering Estimation Details
            "Expected Date of Engineering",
            "Actual Date of Engineering",
            "Engineering Remarks",
            # Costing Estimation Details
            "Expected Date of Costing",
            "Actual Date of Costing",
            "Costing Remarks",
            # Sales Estimation Details
            "Expected Date of Sales",
            "Actual Date of Sales",
            "Sales Remarks",
            # Quote & PO Tracking
            "Quote Date",
            "Quote Value ($)",
            "Open-L1 Date",
            "Open-L1 Value ($)",
            "PO No",
            "PO Receipt Date",
            "PO Value ($)",
            "Lost Value ($)",
            # Line Items & Finished Goods
            "FG Part No",
            "FG Description",
            "FG Quantity",
            # Overall Remarks
            "Remarks",
        ],
        "hints": [
            "Project number (optional, e.g. TISPL-4001; auto-generated if left blank)",
            "Project title",
            "RFQ / Enquiry reference number",
            "Customer company name (e.g. Acme Corp)",
            "Strategic Business Unit (e.g. DEFENCE, AEROSPACE)",
            "Division name (e.g. BANGALORE, CHENNAI)",
            "RFQ Category (e.g. FIRM, BUDGETARY)",
            "Pending with Engg / Pending with Costing / Pending with Sales / Sales to Quote / Quote Submitted / Won / Lost",
            "Date format: YYYY-MM-DD",
            "Date format: YYYY-MM-DD",
            "Sales rep username (leave blank to self-assign)",
            "Expected completion date: YYYY-MM-DD",
            "Actual completion date: YYYY-MM-DD",
            "Engineering technical notes / remarks",
            "Expected completion date: YYYY-MM-DD",
            "Actual completion date: YYYY-MM-DD",
            "Costing breakdown / remarks",
            "Expected completion date: YYYY-MM-DD",
            "Actual completion date: YYYY-MM-DD",
            "Sales margin / pricing notes",
            "Quotation submission date: YYYY-MM-DD",
            "Quoted amount: Numbers only (e.g. 45000.00)",
            "Open-L1 date: YYYY-MM-DD",
            "Open-L1 amount: Numbers only",
            "Customer Purchase Order number",
            "PO receipt date: YYYY-MM-DD",
            "PO total amount: Numbers only",
            "Lost amount: Numbers only",
            "Part code / number",
            "Part specification / description",
            "Order quantity (integer)",
            "General internal notes",
        ],
        "samples": [
            [
                "TISPL-4001",
                "Subsea Valve Assemblies",
                "RFQ-2026-001",
                "Bharat Electronics Limited-Bangalore",
                "DEFENCE",
                "BANGALORE",
                "FIRM",
                "Pending with Engg",
                "2026-10-01",
                "2026-10-15",
                "salesrep",
                "2026-10-08",
                "",
                "Initial engineering review underway",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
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
                "TISPL-4002",
                "High Pressure Hydraulic Actuator",
                "RFQ-2026-002",
                "Centum Electronics Limited",
                "AEROSPACE",
                "CHENNAI",
                "FIRM",
                "Pending with Costing",
                "2026-09-25",
                "2026-10-10",
                "salesrep",
                "2026-09-28",
                "2026-09-29",
                "Engineering analysis and drawings approved",
                "2026-10-04",
                "",
                "Material cost estimation in progress",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "ACT-HYD-50",
                "High Pressure Hydraulic Actuator 5000 PSI",
                "15",
                "Engg completed; pending costing review",
            ],
            [
                "TISPL-4003",
                "Sonar Transceiver Enclosure",
                "RFQ-2026-003",
                "Tata Advanced Systems",
                "DEFENCE",
                "HYDERABAD",
                "FIRM",
                "Pending with Sales",
                "2026-09-15",
                "2026-10-01",
                "salesrep",
                "2026-09-18",
                "2026-09-20",
                "Structural load simulation completed",
                "2026-09-23",
                "2026-09-24",
                "BOM costing finalized with supplier quotes",
                "2026-09-27",
                "",
                "Sales margin review underway",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "SON-ENC-12",
                "IP68 Submersible Enclosure",
                "8",
                "Engg and Costing completed; in sales margin estimation",
            ],
            [
                "TISPL-4004",
                "Telemetry Antenna Mount",
                "RFQ-2026-004",
                "Centum Electronics Limited",
                "COMMERCIAL",
                "BANGALORE",
                "BUDGETARY",
                "Sales to Quote",
                "2026-09-10",
                "2026-09-25",
                "salesrep",
                "2026-09-13",
                "2026-09-14",
                "Spec sheet validated",
                "2026-09-17",
                "2026-09-18",
                "Standard rate card applied",
                "2026-09-21",
                "2026-09-21",
                "Quote ready for submission",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "ANT-MNT-04",
                "Carbon Fiber Antenna Mount",
                "20",
                "Sales estimation completed; ready to draft quote",
            ],
            [
                "TISPL-4005",
                "Radar Housing Components",
                "RFQ-2026-005",
                "Bharat Electronics Limited-Bangalore",
                "AEROSPACE",
                "CHENNAI",
                "BUDGETARY",
                "Budgetary Quote",
                "2026-09-01",
                "2026-09-20",
                "salesrep",
                "2026-09-05",
                "2026-09-06",
                "Engineering models validated",
                "2026-09-10",
                "2026-09-11",
                "Costing approved",
                "2026-09-14",
                "2026-09-14",
                "Quotation signed off by VP Sales",
                "2026-09-15",
                "45000.00",
                "",
                "",
                "",
                "",
                "",
                "",
                "RAD-9002",
                "CNC Milled Sensor Housing",
                "10",
                "Quotation submitted to customer",
            ],
            [
                "TISPL-4006",
                "Missile Navigation Gyro Casing",
                "RFQ-2026-006",
                "Tata Advanced Systems",
                "DEFENCE",
                "HYDERABAD",
                "FIRM",
                "Won",
                "2026-08-15",
                "2026-09-05",
                "salesrep",
                "2026-08-18",
                "2026-08-20",
                "Custom tooling reviewed",
                "2026-08-24",
                "2026-08-25",
                "Standard margin applied",
                "2026-08-28",
                "2026-08-28",
                "Contract terms agreed",
                "2026-08-29",
                "120000.00",
                "2026-09-02",
                "120000.00",
                "PO-TAS-2026-881",
                "2026-09-10",
                "120000.00",
                "",
                "NAV-GYRO-01",
                "Hardened Aerospace Grade Housing",
                "50",
                "Won contract; PO received and confirmed",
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

        # 2. Clean Sample rows directly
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
