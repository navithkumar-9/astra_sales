from django.db import models
from django.utils import timezone
from core.models.base import TimeStampedModel
from core.models.user import User
from core.models.sbu import SBU
from core.models.division import Division
from core.models.fg import FG
from core.models.rfq import RFQ
from core.models.customer import Customer
from datetime import datetime
from django.core.exceptions import ValidationError as DjangoValidationError

class Enquiry(TimeStampedModel):
    project_number = models.CharField(max_length=50, unique=True)
    rfq_date = models.DateField()
    rfq_no = models.CharField(max_length=255, db_index=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='enquiries')
    sbu = models.ForeignKey(SBU, on_delete=models.PROTECT, related_name='enquiries')
    project_name = models.CharField(max_length=255, db_index=True, blank=True, default='')
    division = models.ForeignKey(Division, on_delete=models.PROTECT, related_name='enquiries')
    rfq_due_date = models.DateField()
    rfq_due_time = models.TimeField()
    rfq_assign_date = models.DateField()
    rfq_type = models.ForeignKey(RFQ, on_delete=models.PROTECT, related_name='enquiries')
    fg_type = models.ForeignKey(FG, on_delete=models.PROTECT, related_name='enquiries')
    sales_rep = models.ForeignKey(User, on_delete=models.PROTECT, related_name='assigned_enquiries')

    ed_of_engg = models.DateField(null=True, blank=True)
    actual_date_of_engg = models.DateField(null=True, blank=True)
    engg_remarks = models.TextField(blank=True, default='')
    
    ed_of_costing = models.DateField(null=True, blank=True)
    actual_date_of_costing = models.DateField(null=True, blank=True)
    costing_remarks = models.TextField(blank=True, default='')
    
    ed_of_sales = models.DateField(null=True, blank=True)
    actual_date_of_sales = models.DateField(null=True, blank=True)
    sales_remarks = models.TextField(blank=True, default='')
    
    class StatusChoices(models.TextChoices):
        PENDING_ENGG = 'Pending with Engg', 'Pending with Engineering'
        PENDING_COSTING = 'Pending with Costing', 'Pending with Costing'
        SALES_TO_QUOTE = 'Sales to Quote', 'Sales to Quote'
        PENDING_SALES = 'Pending with Sales', 'Pending with Sales'
        QUOTE_SUBMITTED = 'Quote Submitted', 'Quote Submitted'
        ON_HOLD = 'On Hold', 'On Hold'
        OPEN_L1 = 'Open - L1', 'Open - L1'
        WON = 'Won', 'Won'
        LOST = 'Lost', 'Lost'
        REGRETTED = 'Regretted', 'Regretted'
        QUOTE_REGRETTED = 'Quote Regretted', 'Quote Regretted'
        BUDGETARY_QUOTE = 'Budgetary Quote', 'Budgetary Quote'

    status = models.CharField(
        max_length=50,
        choices=StatusChoices.choices,
        default=StatusChoices.PENDING_ENGG,
        db_index=True
    )
    clarification_to_cs = models.TextField(blank=True, default='')
    clarification_from_cs = models.TextField(blank=True, default='')
    remarks = models.TextField(blank=True, default='')

    quote_date = models.DateField(null=True, blank=True)
    quote_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    open_l1_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    open_l1_date = models.DateField(null=True, blank=True)
    lost_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    po_no = models.CharField(max_length=100, blank=True, default='')
    po_receipt_date = models.DateField(null=True, blank=True)
    po_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    
    rfq_document = models.FileField(upload_to='documents/rfq/', null=True, blank=True)
    po_document = models.FileField(upload_to='documents/po/', null=True, blank=True)

    enquiry_aging = models.IntegerField(null=True, blank=True, db_index=True)
    quote_submission_aging = models.IntegerField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = 'enquiries'
        indexes = [
            models.Index(fields=['-created_at'], name='enq_created_at_desc_idx'),
            models.Index(fields=['status', '-created_at'], name='enq_status_created_idx'),
            models.Index(fields=['rfq_date'], name='enq_rfq_date_idx'),
            models.Index(fields=['rfq_due_date'], name='enq_rfq_due_date_idx'),
            models.Index(fields=['quote_date'], name='enq_quote_date_idx'),
            models.Index(fields=['status', 'sales_rep', 'rfq_date'], name='enq_stat_rep_date_idx'),
            models.Index(fields=['sales_rep', 'rfq_date'], name='enq_rep_date_idx'),
            models.Index(fields=['status', 'customer', 'rfq_date'], name='enq_stat_cust_date_idx'),
            models.Index(fields=['status', 'rfq_due_date'], name='enq_stat_duedate_idx'),
            models.Index(fields=['status', 'rfq_date'], name='enq_status_rfq_date_idx'),
            models.Index(fields=['sales_rep', '-created_at'], name='enq_salesrep_created_idx'),
            models.Index(fields=['status', 'quote_date'], name='enq_stat_quote_date_idx'),
            models.Index(fields=['customer', '-created_at'], name='enq_cust_created_idx'),
        ]
        constraints = [
            models.CheckConstraint(condition=models.Q(quote_value__gte=0), name='check_quote_value_non_negative'),
            models.CheckConstraint(condition=models.Q(open_l1_value__gte=0), name='check_open_l1_value_non_negative'),
            models.CheckConstraint(condition=models.Q(lost_value__gte=0), name='check_lost_value_non_negative'),
            models.CheckConstraint(condition=models.Q(po_value__gte=0), name='check_po_value_non_negative'),
        ]

    def _parse_date(self, date_val):
        if isinstance(date_val, str):
            try:
                return datetime.strptime(date_val, '%Y-%m-%d').date()
            except ValueError:
                try:
                    return datetime.fromisoformat(date_val).date()
                except ValueError:
                    return None
        return date_val

    @property
    def rfq_aging(self):
        if str(self.status).strip().lower() in (str(self.StatusChoices.QUOTE_SUBMITTED).lower(), 'quote submitted'):
            q_date = self._parse_date(self.quote_date) or self._parse_date(self.actual_date_of_sales)
            if q_date:
                delta = timezone.now().date() - q_date
                return max(delta.days, 0)
            return 0
        r_date = self._parse_date(self.rfq_date)
        if not r_date:
            return 0
        delta = timezone.now().date() - r_date
        return max(delta.days, 0)

    @classmethod
    def from_db(cls, db, field_names, values):
        instance = super().from_db(db, field_names, values)
        instance._loaded_rfq_doc_name = (
            values[field_names.index('rfq_document')] if 'rfq_document' in field_names else None
        )
        instance._loaded_po_doc_name = (
            values[field_names.index('po_document')] if 'po_document' in field_names else None
        )
        return instance

    def compute_aging_fields(self):
        """Compute and assign stored enquiry_aging and quote_submission_aging days."""
        q_date = self._parse_date(self.quote_date)
        r_date = self._parse_date(self.rfq_date)
        a_date = self._parse_date(self.actual_date_of_sales)

        if q_date and r_date:
            self.enquiry_aging = max((q_date - r_date).days, 0)
        else:
            self.enquiry_aging = None

        if a_date and q_date:
            self.quote_submission_aging = max((a_date - q_date).days, 0)
        else:
            self.quote_submission_aging = None

    def save(self, *args, **kwargs):
        self.compute_aging_fields()

        if self.status != 'Won':
            update_fields = kwargs.get('update_fields')
            doc_fields_in_update = (
                update_fields is None
                or 'rfq_document' in update_fields
                or 'po_document' in update_fields
            )
            has_doc = bool(self.rfq_document or self.po_document)

            if doc_fields_in_update and has_doc:
                if self.pk:
                    loaded_rfq = getattr(self, '_loaded_rfq_doc_name', None)
                    loaded_po = getattr(self, '_loaded_po_doc_name', None)
                    if loaded_rfq is not None and loaded_po is not None:
                        orig_rfq = loaded_rfq or ''
                        orig_po = loaded_po or ''
                    else:
                        try:
                            orig = Enquiry.objects.only('rfq_document', 'po_document').get(pk=self.pk)
                            orig_rfq = orig.rfq_document.name or ''
                            orig_po = orig.po_document.name or ''
                        except Enquiry.DoesNotExist:
                            orig_rfq, orig_po = '', ''
                    self_rfq = self.rfq_document.name or ''
                    self_po = self.po_document.name or ''
                    if orig_rfq != self_rfq or orig_po != self_po:
                        raise DjangoValidationError(
                            "RFQ and PO documents can only be uploaded after the RFQ status is marked as Won."
                        )
                else:
                    raise DjangoValidationError(
                        "RFQ and PO documents can only be uploaded after the RFQ status is marked as Won."
                    )

        super().save(*args, **kwargs)
        self._loaded_rfq_doc_name = self.rfq_document.name or ''
        self._loaded_po_doc_name = self.po_document.name or ''

    def __str__(self):
        if self.project_name:
            return f"{self.project_number} - {self.project_name}"
        return str(self.project_number)


class EnquiryFGDetail(models.Model):
    enquiry = models.ForeignKey(Enquiry, on_delete=models.CASCADE, related_name='fg_details')
    fg_part_no = models.CharField(max_length=100, db_index=True)
    description = models.TextField(blank=True, default='')
    qty = models.IntegerField()
    transcon_value = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    l1_value = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)

    class Meta:
        db_table = 'enquiry_fg_details'
        constraints = [
            models.CheckConstraint(condition=models.Q(qty__gte=0), name='check_fg_qty_non_negative'),
        ]

    def __str__(self):
        return f"{self.fg_part_no} (Qty: {self.qty})"
