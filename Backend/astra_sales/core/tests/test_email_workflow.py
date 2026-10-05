from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from unittest.mock import patch, MagicMock

from core.models.email_template import EmailTemplate
from core.models.email_campaign import EmailCampaign
from core.models.email_log import EmailLog
from core.models.mail import Mail

from core.services.email_service import EmailService
from core.services.campaign_service import CampaignService
from core.services.email_report_service import EmailReportService
from core.services.template_service import TemplateService
from core.tasks.mail_tasks import (
    send_single_email_task,
    send_email_batch_task,
    dispatch_campaign_task,
)

User = get_user_model()


from django.test import TestCase, override_settings

@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class EmailWorkflowArchitectureTestCase(TestCase):
    def setUp(self):
        Mail.objects.all().delete()
        EmailLog.objects.all().delete()
        EmailCampaign.objects.all().delete()

        self.user, _ = User.objects.get_or_create(
            username="admin_user_workflow",
            defaults={"role": "ADMIN", "name": "System Admin", "password": "password123"}
        )
        self.recipient1 = Mail.objects.create(email="user1@enterprise.com")
        self.recipient2 = Mail.objects.create(email="user2@enterprise.com")

        self.template, _ = EmailTemplate.objects.get_or_create(
            name="Welcome Template Test",
            defaults={
                "subject_template": "Welcome {{ name }}!",
                "body_html_template": "<h1>Hello {{ name }}</h1>",
                "created_by": self.user,
            }
        )

    def tearDown(self):
        EmailLog.objects.all().delete()
        EmailCampaign.objects.all().delete()
        Mail.objects.all().delete()

    def test_header_injection_prevention(self):
        """Verify header injection prevention strips newlines from email headers."""
        malicious_subject = "Important Update\r\nBcc: hacker@malicious.com\r\nSubject: Hacked"
        clean_subject = TemplateService.sanitize_header_value(malicious_subject)

        self.assertNotIn("\r", clean_subject)
        self.assertNotIn("\n", clean_subject)
        self.assertEqual(clean_subject, "Important UpdateBcc: hacker@malicious.comSubject: Hacked")

    def test_transient_vs_permanent_failure_classification(self):
        """Verify SMTP error classification correctly tags transient vs permanent errors."""
        from smtplib import SMTPServerDisconnected, SMTPResponseException, SMTPAuthenticationError

        transient_exc = SMTPServerDisconnected("Server dropped connection")
        permanent_exc = SMTPResponseException(550, b"User unknown")
        auth_exc = SMTPAuthenticationError(535, b"Auth failed")

        self.assertTrue(EmailService.is_transient_error(transient_exc))
        self.assertFalse(EmailService.is_transient_error(permanent_exc))
        self.assertFalse(EmailService.is_transient_error(auth_exc))

    @patch("core.tasks.mail_tasks.send_email_batch_task.delay")
    def test_campaign_lifecycle_and_chunking(self, mock_delay):
        """Verify campaign creation, chunking dispatch, and progress counters."""
        campaign = CampaignService.create_campaign(
            name="Quarterly Newsletter",
            subject="Quarterly Report",
            body_html="<p>Report Content</p>",
            template_id=self.template.id,
            created_by_id=self.user.id,
        )

        self.assertEqual(campaign.status, EmailCampaign.Status.DRAFT)

        # Process chunks for 2 recipients
        result = CampaignService.process_campaign_chunks(campaign.id)
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["dispatched_chunks"], 1)

        # Verify EmailLog entries are created in QUEUED status
        logs = EmailLog.objects.filter(campaign=campaign)
        self.assertEqual(logs.count(), 2)
        self.assertTrue(all(log.status == EmailLog.Status.QUEUED for log in logs))

    @patch("django.core.mail.EmailMessage.send", return_value=1)
    def test_batch_email_execution_and_bulk_update(self, mock_send):
        """Verify batch sending updates log entries in bulk with telemetry."""
        campaign = CampaignService.create_campaign(
            name="Batch Test Campaign",
            subject="Test Subject",
            body_html="<p>Test Body</p>",
            created_by_id=self.user.id,
        )
        CampaignService.process_campaign_chunks(campaign.id)

        log_ids = list(EmailLog.objects.filter(campaign=campaign).values_list("id", flat=True))
        batch_id = campaign.batch_id

        # Run batch task
        res = EmailService.send_batch_emails(log_ids=log_ids, batch_id=batch_id)

        self.assertEqual(res["sent"], 2)
        self.assertEqual(res["failed"], 0)

        # Verify logs updated to SENT
        logs = EmailLog.objects.filter(id__in=log_ids)
        for log in logs:
            self.assertEqual(log.status, EmailLog.Status.SENT)
            self.assertIsNotNone(log.sent_at)
            self.assertIsNotNone(log.processing_duration_ms)
            self.assertTrue(log.provider_message_id.startswith("smtp-"))

    def test_email_analytics_dashboard_performance(self):
        """Verify email analytics stats are computed and returned in < 500ms."""
        import time
        start_time = time.time()

        analytics = EmailReportService.get_dashboard_email_analytics(force_refresh=True)

        elapsed_ms = (time.time() - start_time) * 1000
        self.assertLess(elapsed_ms, 500, "Dashboard email analytics exceeded 500ms SLA")
        self.assertIn("summary", analytics)
        self.assertIn("success_rate", analytics["summary"])
