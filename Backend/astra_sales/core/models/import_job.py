from django.db import models
from core.models.base import TimeStampedModel
from core.models.user import User


class ImportJob(TimeStampedModel):
    """
    Tracks asynchronous bulk import jobs for enquiries, users, and master data types.
    Follows Single Responsibility Principle (SRP).
    """
    ENTITY_CHOICES = [
        ('enquiries', 'Enquiries'),
        ('users', 'Team Members'),
        ('customers', 'Customers'),
        ('sbus', 'SBUs'),
        ('divisions', 'Divisions'),
        ('fgs', 'Finished Goods'),
        ('rfqs', 'RFQ Types'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('PARTIAL', 'Completed with Errors'),
        ('FAILED', 'Failed'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='import_jobs',
        help_text="User who initiated the import"
    )
    entity_type = models.CharField(
        max_length=50,
        choices=ENTITY_CHOICES,
        db_index=True,
        help_text="Type of entity being imported"
    )
    status = models.CharField(
        max_length=20,
        default='PENDING',
        choices=STATUS_CHOICES,
        db_index=True
    )
    file_name = models.CharField(max_length=255)
    file_path = models.CharField(max_length=512)
    file_format = models.CharField(max_length=10, default='csv')  # 'csv' or 'xlsx'

    total_rows = models.IntegerField(default=0)
    processed_rows = models.IntegerField(default=0)
    success_count = models.IntegerField(default=0)
    error_count = models.IntegerField(default=0)

    # Stores structured error details: [{"row": 5, "error": "Invalid date format", "data": {...}}]
    error_log = models.JSONField(default=list, blank=True)

    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'import_jobs'
        ordering = ['-created_at']

    def __str__(self):
        return f"ImportJob #{self.id} ({self.entity_type}) - {self.status} [{self.success_count}/{self.total_rows}]"

    @property
    def progress_pct(self):
        if not self.total_rows:
            return 0
        return min(int((self.processed_rows / self.total_rows) * 100), 100)
