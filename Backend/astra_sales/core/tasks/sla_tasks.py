from celery import shared_task
from django.utils import timezone
from core.models.enquiry import Enquiry
from core.models.activity import Activity
from core.services.cache_service import CacheService
from core.services.workflow_engine import WorkflowEngine
from datetime import timedelta

@shared_task
def check_sla_violations():
    """
    Periodic task to detect enquiries that have been stuck for too long without progress.
    Logs an SLA warning to the activity timeline.
    """
    active_statuses = list(WorkflowEngine.PENDING_STATUSES)
    today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    cutoff_date = timezone.now().date() - timedelta(days=5)
    
    warned_enquiry_ids = set(
        Activity.objects.filter(
            activity_type='SYSTEM',
            description__startswith='🚨 SLA Warning',
            created_at__gte=today_start
        ).values_list('enquiry_id', flat=True)
    )

    violating_enquiries = (
        Enquiry.objects.filter(
            status__in=active_statuses,
            rfq_date__lt=cutoff_date
        )
        .exclude(id__in=warned_enquiry_ids)
        .only('id', 'status', 'rfq_date', 'quote_date')
    )

    new_activities = []
    for enq in violating_enquiries:
        aging = enq.rfq_aging
        new_activities.append(
            Activity(
                enquiry=enq,
                user=None,
                activity_type='SYSTEM',
                description=f"🚨 SLA Warning: Project has been pending in '{enq.status}' for {aging} days."
            )
        )

    if new_activities:
        Activity.objects.bulk_create(new_activities, batch_size=500)
        CacheService.invalidate_enquiry_dependencies()

    return f"SLA check complete. Logged {len(new_activities)} warnings."
