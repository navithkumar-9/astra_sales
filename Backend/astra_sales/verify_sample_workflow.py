"""
Verification script for Astra Sales:
1. Validates the 5-step workflow lifecycle with a sample record.
2. Validates backward status demotion when fields are cleared.
3. Validates import validation logic.
4. Validates export financial year scoping.
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'astra_sales.settings')
django.setup()

from datetime import date
from decimal import Decimal
from core.models.user import User
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.rfq import RFQ
from core.models.fg import FG
from core.models.enquiry import Enquiry
from core.services.enquiry_service import EnquiryService
from core.services.workflow_engine import WorkflowEngine
from core.services.importer.validators.enquiry_validator import EnquiryValidator
from core.services.financial_year_service import FinancialYearService


def run_verification():
    print("=" * 60)
    print("ASTRA SALES - END-TO-END WORKFLOW VERIFICATION")
    print("=" * 60)

    # 0. Setup test actors and master data
    Enquiry.objects.filter(project_number__in=['TEST-FY-2024', 'TEST-FY-2026', 'RFQ-TEJAS-2026-001']).delete()
    Enquiry.objects.filter(rfq_no='RFQ-TEJAS-2026-001').delete()

    user, _ = User.objects.get_or_create(
        username='verify_admin',
        defaults={'role': 'ADMIN', 'is_staff': True}
    )
    rep, _ = User.objects.get_or_create(
        username='verify_rep',
        defaults={'role': 'SALES_REP'}
    )
    customer, _ = Customer.objects.get_or_create(name='HAL - Bangalore')
    sbu, _ = SBU.objects.get_or_create(name='AEROSPACE')
    division, _ = Division.objects.get_or_create(name='AVIONICS')
    rfq_type, _ = RFQ.objects.get_or_create(name='FIRM')
    fg_type, _ = FG.objects.get_or_create(fg_type='RADAR UNIT')

    # Step 1: Create sample record with empty Actual Date of Engineering
    print("\n[Step 1] Creating Sample Record without Actual Date of Engineering...")
    enquiry = EnquiryService.create_enquiry({
        'project_name': 'Tejas Radar Subsystem',
        'rfq_no': 'RFQ-TEJAS-2026-001',
        'customer': customer,
        'sbu': sbu,
        'division': division,
        'rfq_type': rfq_type,
        'fg_type': fg_type,
        'sales_rep': rep,
        'rfq_date': '2026-08-01',
        'rfq_due_date': '2026-08-20',
        'rfq_due_time': '17:00:00',
        'rfq_assign_date': '2026-08-01',
        'ed_of_engg': '2026-08-10',
    }, user)

    print(f" -> Project Number: {enquiry.project_number}")
    print(f" -> Status: '{enquiry.status}'")
    assert enquiry.status == 'Pending with Engg', f"Expected 'Pending with Engg', got '{enquiry.status}'"
    print(" [PASSED] Rule 1 Verified: Actual Date of Engineering empty -> 'Pending with Engg'")

    # Step 2: Fill Actual Date of Engineering -> should move to Pending with Costing
    print("\n[Step 2] Filling Actual Date of Engineering (Actual Date of Costing is empty)...")
    enquiry = EnquiryService.update_enquiry(
        enquiry,
        {
            'actual_date_of_engg': '2026-08-08',
            'engg_remarks': 'Radar layout approved by engineering.'
        },
        user
    )
    print(f" -> Status: '{enquiry.status}'")
    assert enquiry.status == 'Pending with Costing', f"Expected 'Pending with Costing', got '{enquiry.status}'"
    print(" [PASSED] Rule 2 Verified: Actual Date of Costing empty -> 'Pending with Costing'")

    # Step 3: Fill Actual Date of Costing -> should move to Pending with Sales
    print("\n[Step 3] Filling Actual Date of Costing (Actual Date of Sales is empty)...")
    enquiry = EnquiryService.update_enquiry(
        enquiry,
        {
            'actual_date_of_costing': '2026-08-12',
            'costing_remarks': 'Bill of Materials cost finalized.'
        },
        user
    )
    print(f" -> Status: '{enquiry.status}'")
    assert enquiry.status == 'Pending with Sales', f"Expected 'Pending with Sales', got '{enquiry.status}'"
    print(" [PASSED] Rule 3 Verified: Actual Date of Sales empty -> 'Pending with Sales'")

    # Step 4: Fill Actual Date of Sales (Quote Value is empty) -> should move to Sales to Quote
    print("\n[Step 4] Filling Actual Date of Sales (Quote Value is empty)...")
    enquiry = EnquiryService.update_enquiry(
        enquiry,
        {
            'actual_date_of_sales': '2026-08-14',
            'sales_remarks': 'Pricing approved; ready to generate quotation.'
        },
        user
    )
    print(f" -> Status: '{enquiry.status}'")
    assert enquiry.status == 'Sales to Quote', f"Expected 'Sales to Quote', got '{enquiry.status}'"
    print(" [PASSED] Rule 4 Verified: Quote Value (₹) empty -> 'Sales to Quote'")

    # Step 5: Fill Quote Value -> should move to Quote Submitted
    print("\n[Step 5] Filling Quote Value (₹750,000)...")
    enquiry = EnquiryService.update_enquiry(
        enquiry,
        {
            'quote_date': '2026-08-15',
            'quote_value': Decimal('750000.00'),
        },
        user
    )
    print(f" -> Status: '{enquiry.status}'")
    assert enquiry.status == 'Quote Submitted', f"Expected 'Quote Submitted', got '{enquiry.status}'"
    print(" [PASSED] Rule 5 Verified: Quote Value (₹) non-empty -> 'Quote Submitted'")

    # Step 6: Test backward demotions
    print("\n[Step 6] Testing Bidirectional Flow / Backward Demotions...")
    
    # 6a. Clear Quote Value
    enquiry = EnquiryService.update_enquiry(enquiry, {'quote_value': None}, user)
    print(f" -> Cleared Quote Value -> Status: '{enquiry.status}'")
    assert enquiry.status == 'Sales to Quote', f"Expected 'Sales to Quote', got '{enquiry.status}'"

    # 6b. Clear Actual Date of Sales
    enquiry = EnquiryService.update_enquiry(enquiry, {'actual_date_of_sales': None}, user)
    print(f" -> Cleared Actual Date of Sales -> Status: '{enquiry.status}'")
    assert enquiry.status == 'Pending with Sales', f"Expected 'Pending with Sales', got '{enquiry.status}'"

    # 6c. Clear Actual Date of Costing
    enquiry = EnquiryService.update_enquiry(enquiry, {'actual_date_of_costing': None}, user)
    print(f" -> Cleared Actual Date of Costing -> Status: '{enquiry.status}'")
    assert enquiry.status == 'Pending with Costing', f"Expected 'Pending with Costing', got '{enquiry.status}'"

    # 6d. Clear Actual Date of Engineering
    enquiry = EnquiryService.update_enquiry(enquiry, {'actual_date_of_engg': None}, user)
    print(f" -> Cleared Actual Date of Engineering -> Status: '{enquiry.status}'")
    assert enquiry.status == 'Pending with Engg', f"Expected 'Pending with Engg', got '{enquiry.status}'"
    print(" [PASSED] Bidirectional Demotion Verified successfully!")

    # Step 7: Test Import Validations
    print("\n[Step 7] Testing Import Validations adhering to 5-step rules...")
    validator = EnquiryValidator()

    # Reject if actual engg empty but status is Pending with Costing
    bad_row = {
        'project_name': 'Invalid Enq',
        'customer_name': 'HAL',
        'status': 'Pending with Costing',
        'actual_date_of_engg': None
    }
    is_valid, _, err = validator.validate_row(bad_row, 1)
    assert not is_valid and "When 'Actual Date of Engineering' is empty" in err
    print(" [PASSED] Invalid Import Row Rejected: Expected error triggered.")

    # Auto-infer status when omitted
    auto_row = {
        'project_name': 'Auto Infer Enq',
        'customer_name': 'HAL',
        'actual_date_of_engg': '2026-08-01',
        'actual_date_of_costing': '2026-08-05',
    }
    is_valid, cleaned, _ = validator.validate_row(auto_row, 2)
    assert is_valid and cleaned['status'] == 'Pending with Sales'
    print(f" [PASSED] Automatic Status Inference Verified: Derived '{cleaned['status']}'")

    # Step 8: Test Financial Year Scoping
    print("\n[Step 8] Testing Financial Year scoping for exports...")
    fy_code = FinancialYearService.get_current_fy_code()
    start_date, end_date = FinancialYearService.get_fy_date_range(fy_code)
    print(f" -> Current FY Code: {fy_code} ({start_date} to {end_date})")

    # Create one record in FY 2024-25 and one in current FY 2026-27
    Enquiry.objects.create(
        project_number='TEST-FY-2024',
        rfq_date=date(2024, 6, 1),
        rfq_no='RFQ-2024',
        customer=customer,
        sbu=sbu,
        division=division,
        rfq_due_date=date(2024, 6, 20),
        rfq_due_time='17:00:00',
        rfq_assign_date=date(2024, 6, 1),
        rfq_type=rfq_type,
        fg_type=fg_type,
        sales_rep=rep
    )
    Enquiry.objects.create(
        project_number='TEST-FY-2026',
        rfq_date=date(2026, 6, 1),
        rfq_no='RFQ-2026',
        customer=customer,
        sbu=sbu,
        division=division,
        rfq_due_date=date(2026, 6, 20),
        rfq_due_time='17:00:00',
        rfq_assign_date=date(2026, 6, 1),
        rfq_type=rfq_type,
        fg_type=fg_type,
        sales_rep=rep
    )

    qs_2024 = FinancialYearService.apply_fy_filter(Enquiry.objects.all(), '2024-25')
    assert qs_2024.filter(project_number='TEST-FY-2024').exists()
    assert not qs_2024.filter(project_number='TEST-FY-2026').exists()
    print(" [PASSED] FY 2024-25 Scoped Queryset Verified (only 2024 records returned).")

    qs_2026 = FinancialYearService.apply_fy_filter(Enquiry.objects.all(), '2026-27')
    assert qs_2026.filter(project_number='TEST-FY-2026').exists()
    assert not qs_2026.filter(project_number='TEST-FY-2024').exists()
    print(" [PASSED] FY 2026-27 Scoped Queryset Verified (only 2026 records returned).")

    # Cleanup test records
    Enquiry.objects.filter(project_number__in=['TEST-FY-2024', 'TEST-FY-2026', enquiry.project_number]).delete()
    Enquiry.objects.filter(rfq_no='RFQ-TEJAS-2026-001').delete()

    print("\n" + "=" * 60)
    print("ALL VERIFICATIONS COMPLETED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == '__main__':
    run_verification()
