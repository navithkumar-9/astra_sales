from django.db import models
from core.models.base import TimeStampedModel
from core.models.user import User
from core.models.email_campaign import EmailCampaign


class EmailLog(TimeStampedModel):
    """
    Complete audit trail for every email sent by the system.
    Stores recipient, campaign, timing, retry count, worker, provider ID,
    processing duration, and detailed failure reason.
    Follows Single Responsibility Principle (SRP).
    """

    class Status(models.TextChoices):
        QUEUED = "QUEUED", "Queued"
        SENDING = "SENDING", "Sending"
        SENT = "SENT", "Sent"
        FAILED = "FAILED", "Failed"
        BOUNCED = "BOUNCED", "Bounced"
        REJECTED = "REJECTED", "Rejected"

    campaign = models.ForeignKey(
        EmailCampaign,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="logs",
    )
    recipient_email = models.EmailField(db_index=True)
    subject = models.CharField(max_length=500)
    template_name = models.CharField(max_length=200, blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.QUEUED,
        db_index=True,
    )
    triggered_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="triggered_emails",
    )
    batch_id = models.CharField(
        max_length=64,
        db_index=True,
        help_text="Unique identifier for a batch of emails triggered together.",
    )

    # Timing details
    queued_at = models.DateTimeField(auto_now_add=True, db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    # Execution telemetry
    provider_message_id = models.CharField(max_length=255, blank=True, default="", db_index=True)
    worker_id = models.CharField(max_length=100, blank=True, default="")
    processing_duration_ms = models.PositiveIntegerField(null=True, blank=True, help_text="Duration in milliseconds")
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    # Retry and Failure details
    retry_count = models.PositiveIntegerField(default=0)
    is_transient_failure = models.BooleanField(default=False)
    failure_reason = models.TextField(blank=True, default="")
    smtp_response = models.TextField(blank=True, default="")

    class Meta:
        db_table = "email_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["batch_id", "status"], name="emaillog_batch_status_idx"),
            models.Index(fields=["-queued_at"], name="emaillog_queued_idx"),
            models.Index(fields=["status", "created_at"], name="emaillog_status_created_idx"),
            models.Index(fields=["campaign", "status"], name="emaillog_campaign_status_idx"),
            models.Index(fields=["recipient_email", "status"], name="emaillog_recip_status_idx"),
        ]

    def __str__(self):
        return f"Email to {self.recipient_email} [{self.status}]"
