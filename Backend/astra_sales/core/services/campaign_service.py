import logging
from typing import List, Optional, Dict, Any
from django.utils import timezone
from django.db import transaction

from core.models.email_campaign import EmailCampaign
from core.models.email_log import EmailLog
from core.models.mail import Mail
from core.services.email_service import EmailService

logger = logging.getLogger(__name__)

CHUNK_SIZE = 500  # Stream queryset in batches of 500 recipients


class CampaignService:
    """
    Dedicated Service for Email Campaign lifecycle and chunking dispatch.
    Handles streaming querysets, generating sub-batches, and updating campaign progress.
    Follows Single Responsibility Principle (SRP).
    """

    @classmethod
    def create_campaign(
        cls,
        name: str,
        subject: str,
        body_html: str,
        body_text: str = "",
        template_id: Optional[int] = None,
        created_by_id: Optional[int] = None,
        scheduled_at: Optional[Any] = None,
        attachment_path: str = "",
    ) -> EmailCampaign:
        """Create a new EmailCampaign record in DRAFT status."""
        status = EmailCampaign.Status.SCHEDULED if scheduled_at else EmailCampaign.Status.DRAFT
        campaign = EmailCampaign.objects.create(
            name=name,
            subject=subject,
            body_html=body_html,
            body_text=body_text,
            template_id=template_id,
            created_by_id=created_by_id,
            status=status,
            scheduled_at=scheduled_at,
            attachment_path=attachment_path,
        )
        logger.info(f"Created EmailCampaign id={campaign.id} name='{name}' status={status}")
        return campaign

    @classmethod
    def execute_campaign(
        cls,
        campaign_id: int,
        recipient_emails: Optional[List[str]] = None,
        cc_emails: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Execute campaign delivery directly (used inside Celery workers and background dispatchers).
        Bulk logs recipients, sends emails via pooled SMTP connection, and updates campaign stats.
        Optionally forwards CC email recipients to the batch mailer.
        """
        campaign = EmailCampaign.objects.get(pk=campaign_id)
        campaign.status = EmailCampaign.Status.PROCESSING
        campaign.started_at = timezone.now()
        batch_id = campaign.batch_id or EmailService.generate_batch_id()
        campaign.batch_id = batch_id
        campaign.save(update_fields=["status", "started_at", "batch_id", "updated_at"])

        if recipient_emails is None:
            recipient_emails = list(Mail.objects.values_list("email", flat=True).iterator(chunk_size=CHUNK_SIZE))
        
        total_recipients = len(recipient_emails)
        if total_recipients == 0:
            campaign.status = EmailCampaign.Status.COMPLETED
            campaign.completed_at = timezone.now()
            campaign.save(update_fields=["status", "completed_at", "updated_at"])
            return {"total": 0, "sent": 0, "failed": 0}

        campaign.total_recipients = total_recipients
        campaign.save(update_fields=["total_recipients", "updated_at"])

        attachments = [campaign.attachment_path] if campaign.attachment_path else []
        total_sent = 0
        total_failed = 0

        for i in range(0, total_recipients, CHUNK_SIZE):
            chunk = recipient_emails[i : i + CHUNK_SIZE]
            log_records = [
                EmailLog(
                    campaign=campaign,
                    recipient_email=email_addr,
                    subject=campaign.subject,
                    status=EmailLog.Status.QUEUED,
                    triggered_by=campaign.created_by,
                    batch_id=batch_id,
                )
                for email_addr in chunk
            ]
            EmailLog.objects.bulk_create(log_records, batch_size=CHUNK_SIZE)
            log_ids = list(
                EmailLog.objects.filter(
                    campaign=campaign,
                    batch_id=batch_id,
                    recipient_email__in=chunk,
                    status=EmailLog.Status.QUEUED,
                ).values_list("id", flat=True)
            )

            res = EmailService.send_batch_emails(
                log_ids=log_ids,
                batch_id=batch_id,
                attachments=attachments,
                cc_emails=cc_emails,
            )
            total_sent += res.get("sent", 0)
            total_failed += res.get("failed", 0)

        cls.update_campaign_statistics(campaign.id)
        logger.info(f"Campaign id={campaign_id} finished execution: sent={total_sent}, failed={total_failed}")
        return {"total": total_recipients, "sent": total_sent, "failed": total_failed}

    @classmethod
    def execute_campaign_async(cls, campaign_id: int) -> str:
        """
        Asynchronously trigger a campaign.
        Enqueues `dispatch_campaign_task` to Celery without blocking the API call.
        """
        from core.tasks.mail_tasks import dispatch_campaign_task

        campaign = EmailCampaign.objects.get(pk=campaign_id)
        if campaign.status == EmailCampaign.Status.PROCESSING:
            raise ValueError("Campaign is already in PROCESSING status.")

        campaign.status = EmailCampaign.Status.PROCESSING
        campaign.started_at = timezone.now()
        campaign.batch_id = EmailService.generate_batch_id()
        campaign.save(update_fields=["status", "started_at", "batch_id", "updated_at"])

        # Asynchronously dispatch in background
        dispatch_campaign_task.delay(campaign_id=campaign.id)
        logger.info(f"Dispatched campaign_id={campaign_id} task asynchronously with batch_id={campaign.batch_id}")
        return campaign.batch_id

    @classmethod
    def process_campaign_chunks(cls, campaign_id: int) -> Dict[str, Any]:
        """
        Worker execution method for a campaign:
        1. Streams recipient email addresses in chunks using iterator().
        2. Creates EmailLog objects via bulk_create().
        3. Enqueues parallel Celery sub-tasks (`send_email_batch_task`) for each chunk.
        4. Updates total_recipients count.
        """
        from core.tasks.mail_tasks import send_email_batch_task

        campaign = EmailCampaign.objects.get(pk=campaign_id)
        batch_id = campaign.batch_id or EmailService.generate_batch_id()

        recipient_emails = list(Mail.objects.values_list("email", flat=True).iterator(chunk_size=CHUNK_SIZE))
        total_recipients = len(recipient_emails)

        if total_recipients == 0:
            campaign.status = EmailCampaign.Status.COMPLETED
            campaign.completed_at = timezone.now()
            campaign.save(update_fields=["status", "completed_at", "updated_at"])
            logger.info(f"Campaign id={campaign_id} has 0 recipients. Marked COMPLETED.")
            return {"total": 0, "dispatched_chunks": 0}

        campaign.total_recipients = total_recipients
        campaign.save(update_fields=["total_recipients", "updated_at"])

        # Process in chunks of 500
        dispatched_chunks = 0
        for i in range(0, total_recipients, CHUNK_SIZE):
            chunk = recipient_emails[i : i + CHUNK_SIZE]

            log_records = [
                EmailLog(
                    campaign=campaign,
                    recipient_email=email_addr,
                    subject=campaign.subject,
                    status=EmailLog.Status.QUEUED,
                    triggered_by=campaign.created_by,
                    batch_id=batch_id,
                )
                for email_addr in chunk
            ]

            EmailLog.objects.bulk_create(log_records, batch_size=CHUNK_SIZE)

            # In MySQL, bulk_create does not set PKs on objects in-memory. Fetch IDs from database.
            log_ids = list(
                EmailLog.objects.filter(
                    campaign=campaign,
                    batch_id=batch_id,
                    recipient_email__in=chunk,
                    status=EmailLog.Status.QUEUED,
                ).values_list("id", flat=True)
            )

            # Dispatch sub-task asynchronously to worker queue
            send_email_batch_task.delay(log_ids=log_ids, batch_id=batch_id)
            dispatched_chunks += 1

        logger.info(f"Campaign id={campaign_id} dispatched {dispatched_chunks} chunk tasks for {total_recipients} recipients.")
        return {"total": total_recipients, "dispatched_chunks": dispatched_chunks}

    @classmethod
    def update_campaign_statistics(cls, campaign_id: int) -> EmailCampaign:
        """
        Aggregate sent and failed counts from EmailLog and update campaign status upon completion.
        """
        campaign = EmailCampaign.objects.get(pk=campaign_id)
        logs = EmailLog.objects.filter(campaign=campaign)

        sent_count = logs.filter(status=EmailLog.Status.SENT).count()
        failed_count = logs.filter(status__in=[EmailLog.Status.FAILED, EmailLog.Status.BOUNCED, EmailLog.Status.REJECTED]).count()
        queued_sending_count = logs.filter(status__in=[EmailLog.Status.QUEUED, EmailLog.Status.SENDING]).count()

        campaign.sent_count = sent_count
        campaign.failed_count = failed_count

        if queued_sending_count == 0 and campaign.total_recipients > 0:
            campaign.status = EmailCampaign.Status.COMPLETED if failed_count < campaign.total_recipients else EmailCampaign.Status.FAILED
            campaign.completed_at = timezone.now()

        campaign.save(update_fields=["sent_count", "failed_count", "status", "completed_at", "updated_at"])
        return campaign
