import logging
from typing import Dict, Any, List
from django.db.models import Count, Avg, Q
from django.utils import timezone
from django.core.cache import cache

from core.models.email_log import EmailLog
from core.models.email_campaign import EmailCampaign

logger = logging.getLogger(__name__)

CACHE_TTL_STATS = 300  # 5 minutes cache for dashboard analytics


class EmailReportService:
    """
    Service for Email Analytics, Audit Logs, and Performance Reporting.
    Utilizes pre-aggregated queries and Redis caching to guarantee < 500ms response SLA.
    Follows Single Responsibility Principle (SRP).
    """

    @classmethod
    def get_dashboard_email_analytics(cls, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Get aggregated email reporting statistics.
        Cached in Redis to maintain < 500 ms SLA on dashboard queries.
        """
        cache_key = "email_analytics_dashboard_stats"
        if not force_refresh:
            cached_data = cache.get(cache_key)
            if cached_data:
                return cached_data

        now = timezone.now()
        thirty_days_ago = now - timezone.timedelta(days=30)

        # Aggregate metrics over last 30 days
        qs = EmailLog.objects.filter(queued_at__gte=thirty_days_ago)

        aggregates = qs.aggregate(
            total_emails=Count("id"),
            queued_count=Count("id", filter=Q(status=EmailLog.Status.QUEUED)),
            sending_count=Count("id", filter=Q(status=EmailLog.Status.SENDING)),
            sent_count=Count("id", filter=Q(status=EmailLog.Status.SENT)),
            failed_count=Count("id", filter=Q(status__in=[EmailLog.Status.FAILED, EmailLog.Status.BOUNCED, EmailLog.Status.REJECTED])),
            avg_duration_ms=Avg("processing_duration_ms", filter=Q(status=EmailLog.Status.SENT)),
        )

        total = aggregates["total_emails"] or 0
        sent = aggregates["sent_count"] or 0
        failed = aggregates["failed_count"] or 0
        success_rate = round((sent / total) * 100, 2) if total > 0 else 0.0

        # Campaign summary statistics
        total_campaigns = EmailCampaign.objects.count()
        active_campaigns = EmailCampaign.objects.filter(status=EmailCampaign.Status.PROCESSING).count()

        result = {
            "summary": {
                "total_emails": total,
                "queued": aggregates["queued_count"] or 0,
                "sending": aggregates["sending_count"] or 0,
                "sent": sent,
                "failed": failed,
                "success_rate": success_rate,
                "avg_processing_duration_ms": round(aggregates["avg_duration_ms"] or 0, 2),
                "total_campaigns": total_campaigns,
                "active_campaigns": active_campaigns,
            },
            "last_updated": now.isoformat(),
        }

        cache.set(cache_key, result, timeout=CACHE_TTL_STATS)
        return result

    @classmethod
    def export_email_logs_csv(cls, queryset) -> str:
        """
        Export email logs to CSV format efficiently using streaming iteration.
        """
        import csv
        import io

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "ID", "Batch ID", "Recipient Email", "Subject", "Status",
            "Queued At", "Sent At", "Duration (ms)", "Worker ID", "Retry Count", "Failure Reason"
        ])

        for log in queryset.iterator(chunk_size=1000):
            writer.writerow([
                log.id,
                log.batch_id,
                log.recipient_email,
                log.subject,
                log.status,
                log.queued_at.strftime("%Y-%m-%d %H:%M:%S") if log.queued_at else "",
                log.sent_at.strftime("%Y-%m-%d %H:%M:%S") if log.sent_at else "",
                log.processing_duration_ms or 0,
                log.worker_id or "",
                log.retry_count,
                log.failure_reason or "",
            ])

        return output.getvalue()
