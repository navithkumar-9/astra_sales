from decimal import Decimal, InvalidOperation
from core.models.audit import EnquiryAuditLog


class AuditService:
    AUDIT_FIELDS = (
        'status', 'project_name', 'rfq_no', 'rfq_date', 'rfq_due_date', 'rfq_due_time',
        'customer', 'sbu', 'division', 'rfq_type', 'fg_type', 'sales_rep',
        'quote_value', 'po_value', 'open_l1_value', 'lost_value',
        'ed_of_engg', 'actual_date_of_engg', 'engg_remarks',
        'ed_of_costing', 'actual_date_of_costing', 'costing_remarks',
        'ed_of_sales', 'actual_date_of_sales', 'sales_remarks',
        'remarks', 'clarification_to_cs', 'clarification_from_cs',
        'quote_date', 'open_l1_date', 'po_no', 'po_receipt_date',
    )

    @staticmethod
    def _serialize_value(val):
        if val is None:
            return None
        if hasattr(val, 'id'):
            return str(val.id)
        if hasattr(val, 'pk'):
            return str(val.pk)
        return str(val)

    @staticmethod
    def _values_equal(old_val, new_val, old_str, new_str):
        if old_str == new_str:
            return True
        if isinstance(old_val, Decimal) or isinstance(new_val, Decimal):
            if old_val is None or new_val is None:
                return False
            try:
                return Decimal(str(old_val)) == Decimal(str(new_val))
            except (InvalidOperation, ValueError):
                return False
        return False

    @classmethod
    def capture_snapshot(cls, instance) -> dict:
        """Capture pre-mutation field values so downstream clears and auto-transitions are audited."""
        return {field: getattr(instance, field) for field in cls.AUDIT_FIELDS}

    @classmethod
    def log_enquiry_changes(cls, instance, validated_data, user=None, before_values=None):
        """Record field-level audit logs for modified enquiry attributes."""
        changes = []
        for field in cls.AUDIT_FIELDS:
            if before_values is not None:
                old_val = before_values.get(field)
                new_val = getattr(instance, field)
            elif field in validated_data:
                old_val = getattr(instance, field)
                new_val = validated_data[field]
            else:
                continue

            old_str = cls._serialize_value(old_val)
            new_str = cls._serialize_value(new_val)
            if not cls._values_equal(old_val, new_val, old_str, new_str):
                changes.append(
                    EnquiryAuditLog(
                        enquiry=instance,
                        user=user,
                        field_name=field,
                        old_value=old_str,
                        new_value=new_str,
                    )
                )

        if changes:
            EnquiryAuditLog.objects.bulk_create(changes)
