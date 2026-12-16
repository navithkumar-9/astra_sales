from rest_framework import serializers
from core.models.email_template import EmailTemplate
from core.models.email_campaign import EmailCampaign
from core.models.email_log import EmailLog


class EmailTemplateSerializer(serializers.ModelSerializer):
    created_by_name = serializers.ReadOnlyField(source="created_by.name")

    class Meta:
        model = EmailTemplate
        fields = [
            "id",
            "name",
            "subject_template",
            "body_html_template",
            "body_text_template",
            "variables_schema",
            "is_active",
            "created_by",
            "created_by_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at", "created_by"]


class EmailCampaignSerializer(serializers.ModelSerializer):
    created_by_name = serializers.ReadOnlyField(source="created_by.name")
    template_name = serializers.ReadOnlyField(source="template.name")
    success_rate = serializers.ReadOnlyField()

    class Meta:
        model = EmailCampaign
        fields = [
            "id",
            "name",
            "template",
            "template_name",
            "subject",
            "body_html",
            "body_text",
            "status",
            "total_recipients",
            "sent_count",
            "failed_count",
            "success_rate",
            "scheduled_at",
            "started_at",
            "completed_at",
            "batch_id",
            "created_by",
            "created_by_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "status",
            "total_recipients",
            "sent_count",
            "failed_count",
            "started_at",
            "completed_at",
            "batch_id",
            "created_at",
            "updated_at",
            "created_by",
        ]


class EmailLogSerializer(serializers.ModelSerializer):
    triggered_by_name = serializers.ReadOnlyField(source="triggered_by.name")

    class Meta:
        model = EmailLog
        fields = [
            "id",
            "campaign",
            "recipient_email",
            "subject",
            "template_name",
            "status",
            "triggered_by",
            "triggered_by_name",
            "batch_id",
            "queued_at",
            "started_at",
            "sent_at",
            "completed_at",
            "provider_message_id",
            "worker_id",
            "processing_duration_ms",
            "ip_address",
            "retry_count",
            "is_transient_failure",
            "failure_reason",
            "smtp_response",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
