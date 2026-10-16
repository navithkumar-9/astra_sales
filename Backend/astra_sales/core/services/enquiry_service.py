from django.db import transaction
import logging
from core.models.enquiry import Enquiry, EnquiryFGDetail
from core.services.audit_service import AuditService
from core.services.cache_service import CacheService
from core.metrics import record_enquiry_operation


logger = logging.getLogger(__name__)


def refresh_enquiry_caches_after_commit():
    CacheService.invalidate_enquiry_dependencies()
    # Debounce the heavy async cache recalculation: at most 1 task queued per 30 seconds
    from django.core.cache import cache
    if cache.add("lock:refresh_dashboard_debounce", True, timeout=30):
        try:
            CacheService.refresh_enquiry_dependencies_async()
        except Exception:
            logger.exception("Unable to queue enquiry cache refresh task.")

class EnquiryService:
    @classmethod
    def generate_next_project_number(cls, prefix="TISPL-"):
        """
        Atomically compute and return the next sequential project number.
        Uses an atomic Redis counter for O(1) non-blocking generation with
        fallback to safe database max computation if Redis is unavailable.
        """
        import re
        from django_redis import get_redis_connection

        seq_key = f"seq:project_number:{prefix}"
        try:
            redis_conn = get_redis_connection("default")
            # If the counter key doesn't exist yet, initialize it atomically
            if not redis_conn.exists(seq_key):
                # Calculate current maximum numeric suffix from database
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
            # Fallback if Redis is unreachable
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
        from django.db import IntegrityError
        fg_details_data = validated_data.pop('fg_details', [])
        
        enquiry = None
        for attempt in range(5):
            try:
                with transaction.atomic():
                    project_number = validated_data.get('project_number')
                    # If project_number is empty, blank, or already exists, atomically allocate next
                    if not project_number or Enquiry.objects.filter(project_number=project_number).exists():
                        project_number = cls.generate_next_project_number()
                        validated_data['project_number'] = project_number

                    from core.services.workflow_engine import WorkflowEngine
                    req_status = validated_data.get('status')
                    if not req_status or req_status in WorkflowEngine.PIPELINE_STATUSES:
                        validated_data['status'] = WorkflowEngine.determine_pipeline_status(validated_data)

                    enquiry = Enquiry.objects.create(**validated_data)
                    for detail_data in fg_details_data:
                        detail_copy = detail_data.copy()
                        detail_copy.pop('id', None)
                        EnquiryFGDetail.objects.create(enquiry=enquiry, **detail_copy)
                        
                    # Log default creation activity
                    from core.models.activity import Activity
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
        from core.models.notification import Notification
        from core.models.user import User, RoleChoices
        
        message = f"🔔 Project {enquiry.project_number} has moved to stage '{new_status}'."
        
        users_to_notify = []
        if new_status in ['Pending with Engg', 'Pending with Costing']:
            # Notify RFQ Trackers
            users_to_notify = list(User.objects.filter(role=RoleChoices.RFQ_TRACKER))
        elif new_status in ['Sales to Quote', 'Pending with Sales', 'Quote Submitted']:
            # Notify the assigned Sales Rep
            if enquiry.sales_rep:
                users_to_notify = [enquiry.sales_rep]
        
        # Also notify superadmins and admins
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
        from core.services.workflow_engine import WorkflowEngine
        from core.models.activity import Activity

        # Pessimistic Locking
        instance = Enquiry.objects.select_for_update().get(id=instance.id)

        fg_details_data = validated_data.pop('fg_details', None)

        # Enforce field permissions based on current stage and user role
        WorkflowEngine.enforce_field_permissions(instance, validated_data, user)
        
        # Track audit logs BEFORE mutating the instance in-memory
        AuditService.log_enquiry_changes(instance, validated_data, user)
        
        old_status = instance.status
        explicit_status_requested = 'status' in validated_data and validated_data['status'] != old_status
        new_status = validated_data.get('status', old_status)

        # Apply updates in memory so validate_transition sees the new field values (e.g. dates)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
            
        # Enforce status change logic
        if explicit_status_requested:
            WorkflowEngine.validate_transition(instance, old_status, new_status, user)
            
            # Reset subsequent stage dates if moving backwards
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
            # If in pipeline, automatically derive status based on the 5 workflow rules
            if instance.status in WorkflowEngine.PIPELINE_STATUSES:
                instance.status = WorkflowEngine.determine_pipeline_status(instance)

        # Save the instance
        instance.save()

        # Log status changes and trigger notifications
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

        # Update FG details if provided
        if fg_details_data is not None:
            existing_fgs = {fg.id: fg for fg in instance.fg_details.all()}
            sent_ids = []
            
            for detail_data in fg_details_data:
                fg_id = detail_data.get('id', None)
                if fg_id and fg_id in existing_fgs:
                    # Update existing
                    fg = existing_fgs[fg_id]
                    fg.fg_part_no = detail_data.get('fg_part_no', fg.fg_part_no)
                    fg.description = detail_data.get('description', fg.description)
                    fg.qty = detail_data.get('qty', fg.qty)
                    if 'transcon_value' in detail_data:
                        fg.transcon_value = detail_data['transcon_value']
                    if 'l1_value' in detail_data:
                        fg.l1_value = detail_data['l1_value']
                    fg.save()
                    sent_ids.append(fg_id)
                else:
                    # Create new
                    detail_data.pop('id', None)
                    new_fg = EnquiryFGDetail.objects.create(enquiry=instance, **detail_data)
                    sent_ids.append(new_fg.id)
            
            # Delete any that were not sent in the payload
            for fg_id, fg in existing_fgs.items():
                if fg_id not in sent_ids:
                    fg.delete()

        transaction.on_commit(refresh_enquiry_caches_after_commit)

        return instance
