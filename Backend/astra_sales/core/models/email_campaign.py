from django.db import models
from core.models.base import TimeStampedModel
from core.models.user import User
from core.models.email_template import EmailTemplate


class EmailCampaign(TimeStampedModel):
    """
    Model representing bulk email campaigns.
    Tracks lifecycle, progress counters, scheduling, and metadata.
    Follows Single Responsibility Principle (SRP).
    """

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SCHEDULED = "SCHEDULED", "Scheduled"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"

    name = models.CharField(max_length=255, db_index=True)
    template = models.ForeignKey(
        EmailTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="campaigns",
    )
    subject = models.CharField(max_length=500)
    body_html = models.TextField(blank=True, default="")
    body_text = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    total_recipients = models.PositiveIntegerField(default=0)
    sent_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    scheduled_at = models.DateTimeField(null=True, blank=True, db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="campaigns",
    )
    batch_id = models.CharField(
        max_length=64,
        db_index=True,
        blank=True,
        default="",
        help_text="Unique batch ID for the underlying Celery execution.",
    )
    attachment_path = models.CharField(
        max_length=500,
        blank=True,
        default="",
        help_text="Local file path for email attachments (e.g. CSV reports).",
    )

    class Meta:
        db_table = "email_campaigns"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"], name="campaign_status_created_idx"),
            models.Index(fields=["scheduled_at", "status"], name="campaign_sched_status_idx"),
        ]

    def __str__(self):
        return f"{self.name} [{self.status}] ({self.sent_count}/{self.total_recipients})"

    @property
    def success_rate(self) -> float:
        if self.total_recipients == 0:
            return 0.0
        return round((self.sent_count / self.total_recipients) * 100, 2)
