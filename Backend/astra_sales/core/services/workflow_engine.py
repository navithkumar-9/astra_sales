from rest_framework.exceptions import ValidationError, PermissionDenied
from core.models.enquiry import Enquiry
from decimal import Decimal
from django.db.models import Q
from django.db.models.fields.files import FieldFile

class WorkflowEngine:
    ENGINEERING_FIELDS = {'ed_of_engg', 'actual_date_of_engg', 'engg_remarks'}
    COSTING_FIELDS = {'ed_of_costing', 'actual_date_of_costing', 'costing_remarks'}
    SALES_FIELDS = {
        'ed_of_sales', 'actual_date_of_sales', 'sales_remarks',
        'quote_date', 'quote_value', 'open_l1_value', 'open_l1_date', 'lost_value',
        'po_no', 'po_receipt_date', 'po_value', 'po_document'
    }

    PENDING_STATUSES = (
        'Pending with Engg',
        'Pending with Costing',
        'Pending with Sales',
        'Sales to Quote',
    )

    PIPELINE_STATUSES = {
        'Pending with Engg',
        'Pending with Costing',
        'Pending with Sales',
        'Sales to Quote',
        'Quote Submitted',
    }

    BUDGETARY_STATUSES = (
        'Quote Submitted',
        'Open - L1',
        'Won',
        'Lost',
        'Quote Regretted',
        'Regretted',
        'On Hold',
        'Budgetary Quote',
    )

    @classmethod
    def get_budgetary_filter_q(cls, status_filter: str = "") -> Q:
        """Build the shared Q filter matching budgetary quotes across views and KPIs."""
        if status_filter and status_filter != "Budgetary Quote":
            return (
                Q(rfq_type__name__icontains="Budget") | Q(status="Budgetary Quote")
            ) & Q(status=status_filter)
        return Q(
            rfq_type__name__icontains="Budget",
            status__in=cls.BUDGETARY_STATUSES,
        ) | Q(status="Budgetary Quote")

    ALL_STATUSES = {
        'Pending with Engg', 'Pending with Costing', 'Sales to Quote',
        'Pending with Sales', 'Quote Submitted', 'On Hold', 'Open - L1',
        'Won', 'Lost', 'Regretted', 'Quote Regretted', 'Budgetary Quote'
    }

    VALID_TRANSITIONS = {
        'Pending with Engg': {'Pending with Costing'},
        'Pending with Costing': {'Pending with Sales', 'Pending with Engg'},
        'Pending with Sales': {
            'Sales to Quote', 'Pending with Costing', 'Pending with Engg'
        },
        'Sales to Quote': {
            'Quote Submitted', 'Pending with Sales', 'Pending with Costing', 'Pending with Engg',
            'On Hold', 'Regretted', 'Open - L1', 'Won', 'Lost', 'Quote Regretted', 'Budgetary Quote'
        },
        'Quote Submitted': {
            'Pending with Sales', 'Sales to Quote', 'On Hold', 'Open - L1', 'Won', 'Lost', 'Regretted', 'Quote Regretted', 'Budgetary Quote'
        },
        'On Hold': ALL_STATUSES,
        'Open - L1': ALL_STATUSES,
        'Won': ALL_STATUSES,
        'Lost': ALL_STATUSES,
        'Regretted': ALL_STATUSES,
        'Quote Regretted': ALL_STATUSES,
        'Budgetary Quote': ALL_STATUSES,
    }

    @classmethod
    def determine_pipeline_status(cls, enquiry_or_data) -> str:
        """
        Determines status based on the business rules:
        1. Actual Date of Engineering field is empty means data should be in pending with engineering
        2. Actual Date of Costing field is empty means data should be in pending with Costing
        3. Actual Date of Sales field is empty means data should be in pending with Sales
        4. Quote Value (₹) field is empty means data should be in Sales to Quote
        5. Quote Value (₹) field is non empty means data should be in Quote Submitted
        """

        def get_val(key):
            if hasattr(enquiry_or_data, key):
                return getattr(enquiry_or_data, key)
            elif isinstance(enquiry_or_data, dict):
                return enquiry_or_data.get(key)
            return None

        actual_engg = get_val('actual_date_of_engg')
        actual_costing = get_val('actual_date_of_costing')
        actual_sales = get_val('actual_date_of_sales')
        quote_val = get_val('quote_value')

        if not actual_engg:
            return 'Pending with Engg'

        if not actual_costing:
            return 'Pending with Costing'

        if not actual_sales:
            return 'Pending with Sales'

        if quote_val is None or quote_val == '':
            return 'Sales to Quote'
        if isinstance(quote_val, (int, float, Decimal)) and quote_val <= 0:
            return 'Sales to Quote'

        return 'Quote Submitted'

    @classmethod
    def validate_transition(cls, enquiry: Enquiry, old_status: str, new_status: str, user):
        """
        Validate if the status transition is allowed.
        Enforces 'no skipping stages' and verifies stage change permissions.
        """
        if old_status == new_status:
            return

        if user and user.role in ['SUPERADMIN', 'ADMIN', 'RFQ_TRACKER']:
            return

        allowed = cls.VALID_TRANSITIONS.get(old_status, set())
        if new_status not in allowed:
            raise ValidationError({
                "status": f"Invalid stage transition from '{old_status}' to '{new_status}'. Users cannot skip stages."
            })

        cls.validate_mandatory_fields_for_transition(enquiry, old_status, new_status)

    @classmethod
    def validate_mandatory_fields_for_transition(cls, enquiry: Enquiry, old_status: str, new_status: str):
        """
        Ensure all required fields for the new stage are satisfied before moving into it.
        """
        if new_status == 'Pending with Costing':
            if not enquiry.actual_date_of_engg:
                raise ValidationError({
                    "non_field_errors": "Cannot move to 'Pending with Costing'. Actual Date of Engineering is mandatory."
                })

        elif new_status == 'Pending with Sales':
            if not enquiry.actual_date_of_engg or not enquiry.actual_date_of_costing:
                raise ValidationError({
                    "non_field_errors": "Cannot move to 'Pending with Sales'. Actual Date of Engineering and Costing are mandatory."
                })

        elif new_status == 'Sales to Quote':
            if not enquiry.actual_date_of_engg or not enquiry.actual_date_of_costing or not enquiry.actual_date_of_sales:
                raise ValidationError({
                    "non_field_errors": "Cannot move to 'Sales to Quote'. Actual Date of Engineering, Costing, and Sales are mandatory."
                })
            if enquiry.quote_value is not None and enquiry.quote_value != '' and enquiry.quote_value > 0:
                raise ValidationError({
                    "non_field_errors": "Cannot move to 'Sales to Quote'. Quote Value (₹) must be empty for Sales to Quote."
                })

        elif new_status == 'Quote Submitted':
            if not enquiry.actual_date_of_engg or not enquiry.actual_date_of_costing or not enquiry.actual_date_of_sales:
                raise ValidationError({
                    "non_field_errors": "Cannot move to 'Quote Submitted'. Actual Date of Engineering, Costing, and Sales are mandatory."
                })
            if enquiry.quote_value is None or enquiry.quote_value == '' or enquiry.quote_value <= 0:
                raise ValidationError({
                    "non_field_errors": "Cannot move to 'Quote Submitted'. Quote Value (₹) is mandatory and must be greater than zero."
                })

    @classmethod
    def enforce_field_permissions(cls, enquiry: Enquiry, validated_data: dict, user):
        """
        Enforce Field Permissions Matrix.
        Raises PermissionDenied if a user attempts to edit a read-only field for the current stage.
        """
        if not user:
            return

        if getattr(user, 'access_level', None) == 'VIEW':
            raise PermissionDenied("You have view-only access and cannot modify enquiry fields.")

        if user.role in ['SUPERADMIN', 'ADMIN']:
            return


        current_status = enquiry.status

        if current_status == 'Pending with Engg':
            if user.role not in ['RFQ_TRACKER', 'SALES_REP']:
                cls.check_modified_fields(validated_data, enquiry, cls.ENGINEERING_FIELDS, "Engineering fields are read-only for your role in this stage.")
            cls.check_modified_fields(validated_data, enquiry, cls.COSTING_FIELDS, "Costing fields are read-only in this stage.")
            cls.check_modified_fields(validated_data, enquiry, cls.SALES_FIELDS, "Sales fields are read-only in this stage.")

        elif current_status == 'Pending with Costing':
            cls.check_modified_fields(validated_data, enquiry, cls.ENGINEERING_FIELDS, "Engineering fields are read-only in this stage.")
            if user.role not in ['RFQ_TRACKER', 'SALES_REP']:
                cls.check_modified_fields(validated_data, enquiry, cls.COSTING_FIELDS, "Costing fields are read-only for your role in this stage.")
            cls.check_modified_fields(validated_data, enquiry, cls.SALES_FIELDS, "Sales fields are read-only in this stage.")

        elif current_status == 'Sales to Quote':
            cls.check_modified_fields(validated_data, enquiry, cls.ENGINEERING_FIELDS, "Engineering fields are read-only in this stage.")
            cls.check_modified_fields(validated_data, enquiry, cls.COSTING_FIELDS, "Costing fields are read-only in this stage.")
            if user.role not in ['SALES_REP', 'RFQ_TRACKER']:
                cls.check_modified_fields(validated_data, enquiry, cls.SALES_FIELDS, "Sales fields are read-only for your role in this stage.")

        elif current_status in ['Pending with Sales', 'Quote Submitted', 'Budgetary Quote']:
            if user.role not in ['RFQ_TRACKER', 'SALES_REP']:
                cls.check_modified_fields(validated_data, enquiry, cls.ENGINEERING_FIELDS | cls.COSTING_FIELDS | cls.SALES_FIELDS, "Only Sales Reps and RFQ Trackers can edit fields in this stage.")

    @staticmethod
    def check_modified_fields(validated_data: dict, enquiry: Enquiry, restricted_fields: set, error_message: str):
        for field in restricted_fields:
            if field in validated_data:
                existing_val = getattr(enquiry, field)
                new_val = validated_data[field]
                if existing_val != new_val:
                    if not existing_val and not new_val:
                        continue
                    
                    if isinstance(existing_val, FieldFile) and isinstance(new_val, str):
                        if existing_val.name == new_val or (existing_val and existing_val.url == new_val):
                            continue
                        if existing_val and existing_val.name and new_val.endswith(existing_val.name):
                            continue
                            
                    raise PermissionDenied(f"Permission Denied: {error_message} (field: '{field}')")
