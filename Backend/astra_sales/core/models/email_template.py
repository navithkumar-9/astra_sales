from django.db import models
from core.models.base import TimeStampedModel
from core.models.user import User


class EmailTemplate(TimeStampedModel):
    """
    Model for email templates with dynamic variable placeholders.
    Follows Single Responsibility Principle (SRP).
    """

    name = models.CharField(max_length=200, unique=True, db_index=True)
    subject_template = models.CharField(max_length=500)
    body_html_template = models.TextField()
    body_text_template = models.TextField(blank=True, default="")
    variables_schema = models.JSONField(
        default=dict,
        blank=True,
        help_text="JSON schema describing dynamic variables (e.g. {'name': 'str'})",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="email_templates",
    )

    class Meta:
        db_table = "email_templates"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} [{'Active' if self.is_active else 'Inactive'}]"
