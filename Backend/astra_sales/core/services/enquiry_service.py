from django.db import transaction
import logging
from datetime import timedelta
from core.models.enquiry import Enquiry, EnquiryFGDetail
from core.services.audit_service import AuditService
from core.services.cache_service import CacheService
from core.services.financial_year_service import FinancialYearService
from core.metrics import record_enquiry_operation
from django.core.cache import cache
from django.db.models import Q, Exists, OuterRef
from django.utils import timezone
import re
from django_redis import get_redis_connection
from django.db import IntegrityError
from core.services.workflow_engine import WorkflowEngine
from core.models.activity import Activity
from core.models.notification import Notification
from core.models.user import User, RoleChoices


logger = logging.getLogger(__name__)


def refresh_enquiry_caches_after_commit():
    CacheService.invalidate_enquiry_dependencies()
    if cache.add("lock:refresh_dashboard_debounce", True, timeout=30):
        try:
            CacheService.refresh_enquiry_dependencies_async()
        except Exception:
            logger.exception("Unable to queue enquiry cache refresh task.")


def schedule_enquiry_cache_refresh():
    """Schedule cache invalidation and async refresh once the current DB transaction commits."""
    transaction.on_commit(refresh_enquiry_caches_after_commit)

class EnquiryService:
    @staticmethod
    def apply_filters(queryset, params, exclude_fields=None, apply_default_fy=True, user=None):
        """
        Apply shared enquiry list/export/facet filters to a queryset.
        `exclude_fields` can skip specific facet keys (e.g. {'customer'}) for self-excluding dropdown options.
        """
        if not params:
            params = {}
        exclude_fields = set(exclude_fields or ())

        def get_str(key):
            val = params.get(key)
            return str(val).strip() if val is not None else ""

        status = get_str("status")
        is_budgetary = get_str("is_budgetary").lower()
        is_pipeline = get_str("is_pipeline").lower()

        if is_budgetary == "true" or status == "Budgetary Quote":
            queryset = queryset.filter(WorkflowEngine.get_budgetary_filter_q(status))
        elif status == "Regretted":
            queryset = queryset.filter(status__in=["Regretted", "Quote Regretted"])
        elif status:
            queryset = queryset.filter(status=status)
        elif is_pipeline == "true":
            queryset = queryset.filter(status__in=WorkflowEngine.PIPELINE_STATUSES)

        rfq_no = get_str("rfq_no")
        if rfq_no:
            queryset = queryset.filter(rfq_no__icontains=rfq_no)

        project_name = get_str("project_name")
        if project_name:
            queryset = queryset.filter(project_name__icontains=project_name)

        for fk_field in ("customer", "sales_rep", "division", "sbu"):
            if fk_field in exclude_fields:
                continue
            if fk_field == "sales_rep" and user and getattr(user, "role", None) == RoleChoices.SALES_REP:
                continue
            val = get_str(fk_field) or get_str(f"{fk_field}_id")
            if val and val.isdigit():
                queryset = queryset.filter(**{f"{fk_field}_id": int(val)})

        rfq_type = get_str("rfq_type")
        if rfq_type:
            if rfq_type.isdigit():
                queryset = queryset.filter(rfq_type_id=int(rfq_type))
            else:
                queryset = queryset.filter(rfq_type__name__icontains=rfq_type)

        rfq_due_date = get_str("rfq_due_date")
        if rfq_due_date:
            queryset = queryset.filter(rfq_due_date=rfq_due_date)

        fg_part_no = get_str("fg_part_no")
        if fg_part_no:
            queryset = queryset.filter(
                Exists(
                    EnquiryFGDetail.objects.filter(
                        enquiry_id=OuterRef("pk"),
                        fg_part_no__icontains=fg_part_no,
                    )
                )
            )

        rfq_date_from = get_str("rfq_date_from") or get_str("start_date")
        if rfq_date_from:
            queryset = queryset.filter(rfq_date__gte=rfq_date_from)

        rfq_date_to = get_str("rfq_date_to") or get_str("end_date")
        if rfq_date_to:
            queryset = queryset.filter(rfq_date__lte=rfq_date_to)

        financial_year = get_str("financial_year")
        if not rfq_date_from and not rfq_date_to:
            if financial_year:
                if financial_year.lower() != "all":
                    queryset = FinancialYearService.apply_fy_filter(queryset, financial_year)
            elif apply_default_fy and get_str("all_years").lower() != "true":
                queryset = FinancialYearService.apply_fy_filter(
                    queryset, FinancialYearService.get_current_fy_code()
                )

        aging_type = get_str("aging_type") or "enquiry_aging"
        if aging_type in ("enquiry_aging", "quote_submission_aging"):
            aging_min = get_str("aging_min")
            if aging_min and aging_min.isdigit():
                queryset = queryset.filter(**{f"{aging_type}__gte": int(aging_min)})

            aging_max = get_str("aging_max")
            if aging_max and aging_max.isdigit():
                queryset = queryset.filter(**{f"{aging_type}__lte": int(aging_max)})

        quoted_over_90 = get_str("quoted_over_90").lower()
        if quoted_over_90 == "true":
            date_90_days_ago = timezone.now().date() - timedelta(days=90)
            queryset = queryset.filter(
                status="Quote Submitted",
                quote_date__lte=date_90_days_ago,
            )

        return queryset

    @classmethod
    def generate_next_project_number(cls, prefix="TISPL-"):
        """
        Atomically compute and return the next sequential project number.
        Uses an atomic Redis counter for O(1) non-blocking generation with
        fallback to safe database max computation if Redis is unavailable.
        """

        seq_key = f"seq:project_number:{prefix}"
        try:
            redis_conn = get_redis_connection("default")
            if not redis_conn.exists(seq_key):
                recent_numbers = (
                    Enquiry.objects.filter(project_number__startswith=prefix)
                    .order_by('-id')[:100]
                    .values_list('project_number', flat=True)
                )
                max_num = 4000
                for pn in recent_numbers:
                    match = re.search(r'\d+', pn)
                    if match:
                        val = int(match.group())
                        if val > max_num:
                            max_num = val
                redis_conn.setnx(seq_key, max_num)

            next_num = redis_conn.incr(seq_key)
            return f"{prefix}{next_num}"
        except Exception:
            latest = (
                Enquiry.objects.filter(project_number__startswith=prefix)
                .order_by('-id')
                .values_list('project_number', flat=True)
                .first()
            )
            max_num = 4000
            if latest:
                match = re.search(r'\d+', latest)
                if match:
                    max_num = max(max_num, int(match.group()))
            next_num = max_num + 1
            while Enquiry.objects.filter(project_number=f"{prefix}{next_num}").exists():
                next_num += 1
            return f"{prefix}{next_num}"

    @classmethod
    def create_enquiry(cls, validated_data, user=None):
        fg_details_data = validated_data.pop('fg_details', [])
        
        enquiry = None
        for attempt in range(5):
            try:
                with transaction.atomic():
                    project_number = validated_data.get('project_number')
                    if not project_number or Enquiry.objects.filter(project_number=project_number).exists():
                        project_number = cls.generate_next_project_number()
                        validated_data['project_number'] = project_number

                    if not validated_data.get('project_name'):
                        validated_data['project_name'] = project_number

                    req_status = validated_data.get('status')
                    if not req_status or req_status in WorkflowEngine.PIPELINE_STATUSES:
                        validated_data['status'] = WorkflowEngine.determine_pipeline_status(validated_data)

                    enquiry = Enquiry.objects.create(**validated_data)
                    if fg_details_data:
                        fg_objects = [
                            EnquiryFGDetail(
                                enquiry=enquiry,
                                **{k: v for k, v in detail_data.items() if k != 'id'},
                            )
                            for detail_data in fg_details_data
                        ]
                        EnquiryFGDetail.objects.bulk_create(fg_objects)

                    creator_name = user.name or user.username if user else 'System'
                    Activity.objects.create(
                        enquiry=enquiry,
                        user=user,
                        activity_type='SYSTEM',
                        description=f"🚨 Project registered and created by {creator_name}."
                    )
                    break
            except IntegrityError as e:
                if 'project_number' in str(e).lower() and attempt < 4:
                    validated_data['project_number'] = None
                    continue
                raise

        record_enquiry_operation("create", True)
        refresh_enquiry_caches_after_commit()
        return enquiry

    @staticmethod
    def send_stage_notifications(enquiry, new_status):
        
        message = f"🔔 Project {enquiry.project_number} has moved to stage '{new_status}'."
        
        users_to_notify = []
        if new_status in ['Pending with Engg', 'Pending with Costing']:
            users_to_notify = list(User.objects.filter(role=RoleChoices.RFQ_TRACKER))
        elif new_status in ['Sales to Quote', 'Pending with Sales', 'Quote Submitted']:
            if enquiry.sales_rep:
                users_to_notify = [enquiry.sales_rep]
        
        admins = list(User.objects.filter(role__in=[RoleChoices.SUPERADMIN, RoleChoices.ADMIN]))
        all_recipients = set(users_to_notify + admins)
        
        notifications = [
            Notification(user=u, message=message, notification_type='STAGE_CHANGE')
            for u in all_recipients
        ]
        Notification.objects.bulk_create(notifications)

    @staticmethod
    @transaction.atomic
    def update_enquiry(instance, validated_data, user=None):

        instance = Enquiry.objects.select_for_update().get(id=instance.id)

        fg_details_data = validated_data.pop('fg_details', None)

        WorkflowEngine.enforce_field_permissions(instance, validated_data, user)
        before_values = AuditService.capture_snapshot(instance)

        old_status = instance.status
        explicit_status_requested = 'status' in validated_data and validated_data['status'] != old_status
        new_status = validated_data.get('status', old_status)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if explicit_status_requested:
            WorkflowEngine.validate_transition(instance, old_status, new_status, user)

            if new_status == 'Pending with Engg':
                instance.ed_of_engg = None
                instance.actual_date_of_engg = None
                instance.ed_of_costing = None
                instance.actual_date_of_costing = None
                instance.ed_of_sales = None
                instance.actual_date_of_sales = None
                instance.quote_value = None
            elif new_status == 'Pending with Costing':
                instance.ed_of_costing = None
                instance.actual_date_of_costing = None
                instance.ed_of_sales = None
                instance.actual_date_of_sales = None
                instance.quote_value = None
            elif new_status == 'Pending with Sales':
                instance.ed_of_sales = None
                instance.actual_date_of_sales = None
                instance.quote_value = None
            elif new_status == 'Sales to Quote':
                instance.quote_value = None
        else:
            if instance.status in WorkflowEngine.PIPELINE_STATUSES:
                instance.status = WorkflowEngine.determine_pipeline_status(instance)

        instance.save()
        AuditService.log_enquiry_changes(
            instance,
            validated_data,
            user=user,
            before_values=before_values,
        )

        user_name = user.name or user.username if user else 'System'
        if old_status != instance.status:
            if explicit_status_requested:
                desc = f"📋 Stage manually updated from '{old_status}' to '{instance.status}' by {user_name}."
            else:
                desc = f"🤖 Stage automatically updated from '{old_status}' to '{instance.status}' (workflow rules applied)."
            Activity.objects.create(
                enquiry=instance,
                user=user if explicit_status_requested else None,
                activity_type='SYSTEM',
                description=desc
            )
            EnquiryService.send_stage_notifications(instance, instance.status)

        if fg_details_data is not None:
            existing_fgs = {fg.id: fg for fg in instance.fg_details.all()}
            sent_ids = set()
            to_update = []
            to_create = []

            for detail_data in fg_details_data:
                fg_id = detail_data.get('id')
                if fg_id and fg_id in existing_fgs:
                    fg = existing_fgs[fg_id]
                    fg.fg_part_no = detail_data.get('fg_part_no', fg.fg_part_no)
                    fg.description = detail_data.get('description', fg.description)
                    fg.qty = detail_data.get('qty', fg.qty)
                    if 'transcon_value' in detail_data:
                        fg.transcon_value = detail_data['transcon_value']
                    if 'l1_value' in detail_data:
                        fg.l1_value = detail_data['l1_value']
                    to_update.append(fg)
                    sent_ids.add(fg_id)
                else:
                    to_create.append(
                        EnquiryFGDetail(
                            enquiry=instance,
                            **{k: v for k, v in detail_data.items() if k != 'id'},
                        )
                    )

            if to_update:
                EnquiryFGDetail.objects.bulk_update(
                    to_update,
                    ['fg_part_no', 'description', 'qty', 'transcon_value', 'l1_value'],
                )
            if to_create:
                EnquiryFGDetail.objects.bulk_create(to_create)

            to_delete_ids = [fg_id for fg_id in existing_fgs if fg_id not in sent_ids]
            if to_delete_ids:
                EnquiryFGDetail.objects.filter(enquiry=instance, id__in=to_delete_ids).delete()

        schedule_enquiry_cache_refresh()

        return instance
