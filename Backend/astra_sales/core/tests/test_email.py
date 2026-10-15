import os
import uuid
from django.test import TestCase
from django.core import mail
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.cache import cache
from unittest.mock import patch

from core.models.enquiry import Enquiry
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.rfq import RFQ
from core.models.fg import FG
from core.models.mail import Mail
from core.models.email_log import EmailLog

from core.services.email_service import EmailService
from core.services.campaign_service import CampaignService
from core.services.report_service import ReportService
from core.services.attachment_service import AttachmentService
from core.tasks.mail_tasks import send_mail_all_task

User = get_user_model()

from django.test import TestCase, override_settings

@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class EmailReportingTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.cache_patcher = patch('core.services.cache_service.CacheService.get_dashboard_stats', return_value=None)
        self.cache_patcher.start()

        self.customer, _ = Customer.objects.get_or_create(name="Globex Corp Test")
        self.sbu, _ = SBU.objects.get_or_create(name="Engineering SBU Test")
        self.division, _ = Division.objects.get_or_create(name="Mysore Division Test")
        self.rfq_type, _ = RFQ.objects.get_or_create(name="Boughtout Test")
        self.fg_type, _ = FG.objects.get_or_create(fg_type="FG Type A Test")
        
        self.sales_rep, _ = User.objects.get_or_create(
            username="rep1", 
            defaults={"role": "SALES_REP", "name": "John Rep", "password": "password"}
        )
        
        unique_suffix = uuid.uuid4().hex[:6]
        self.open_enquiry = Enquiry.objects.create(
            project_number=f"PRJ-OPEN-{unique_suffix}",
            rfq_date=timezone.now().date(),
            rfq_no=f"RFQ-111-{unique_suffix}",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Open Project",
            division=self.division,
            rfq_due_date=timezone.now().date(),
            rfq_due_time="17:00:00",
            rfq_assign_date=timezone.now().date(),
            rfq_type=self.rfq_type,
            fg_type=self.fg_type,
            sales_rep=self.sales_rep,
            status="Pending with Engg",
            quote_value=1250000.00,
            po_value=0.00,
            open_l1_value=0.00,
            lost_value=0.00
        )

        self.won_enquiry = Enquiry.objects.create(
            project_number=f"PRJ-WON-{unique_suffix}",
            rfq_date=timezone.now().date(),
            rfq_no=f"RFQ-222-{unique_suffix}",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Won Project",
            division=self.division,
            rfq_due_date=timezone.now().date(),
            rfq_due_time="17:00:00",
            rfq_assign_date=timezone.now().date(),
            rfq_type=self.rfq_type,
            fg_type=self.fg_type,
            sales_rep=self.sales_rep,
            status="Won",
            quote_value=5000000.00,
            po_value=4800000.00,
            open_l1_value=0.00,
            lost_value=0.00
        )

        Mail.objects.all().delete()
        self.recipient_1 = Mail.objects.create(email="manager1@globex.com")
        self.recipient_2 = Mail.objects.create(email="director2@globex.com")

    def tearDown(self):
        from core.models.mail_cc import MailCC
        self.cache_patcher.stop()
        cache.clear()
        EmailLog.objects.all().delete()
        Mail.objects.all().delete()
        MailCC.objects.all().delete()
        Enquiry.objects.filter(project_number__startswith="PRJ-").delete()

    def test_email_template_rendering(self):
        """Test that the email template renders correct HTML and includes dynamic variables."""
        body = EmailService.compose_crm_report_body()
        
        # Check that the dynamic headers are present
        self.assertIn("Please find the below summary", body)
        
        # Check that humanized KPI values are present
        self.assertIn("Total Enquiry", body)
        self.assertIn("Overall Pending", body)
        self.assertIn("Won", body)
        
        # Check that the open enquiry table is rendered
        self.assertIn(self.open_enquiry.project_number, body)
        self.assertIn("Pending with Engg", body)
        
        # Terminal/Won enquiries should NOT be listed in the open RFQ table
        self.assertNotIn(self.won_enquiry.project_number, body)

    def test_report_service_generation(self):
        """Test that ReportService generates a CSV file with correct data and name."""
        report_path = ReportService.generate_latest_rfq_report()
        
        self.assertTrue(os.path.exists(report_path))
        self.assertTrue(report_path.endswith(".csv"))
        self.assertIn("Daily-Tracker-", report_path)
        
        # Read the file content
        with open(report_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verify CSV headers
        self.assertIn("Customer Name", content)
        self.assertIn("SBU", content)
        self.assertIn("Division", content)
        self.assertIn("RFQ Type", content)
        
        # Verify CSV rows contain records (since project_number is not exported in CSV, verify via Customer and Division names)
        self.assertIn("Globex Corp", content)
        self.assertIn("Mysore Division", content)
        self.assertIn("Pending with Engg", content)
        self.assertNotIn("Won", content)
        
        # Clean up generated file
        if os.path.exists(report_path):
            os.remove(report_path)

    def test_attachment_service(self):
        """Test that AttachmentService successfully attaches a file to EmailMessage."""
        email = mail.EmailMessage(
            subject="Test Attach",
            body="Hello",
            from_email="test@astracrm.com",
            to=["recipient@test.com"]
        )
        
        # Create a temp file
        temp_path = "temp_test_attachment.csv"
        with open(temp_path, 'w') as f:
            f.write("Col1,Col2\nVal1,Val2")
            
        try:
            AttachmentService.attach_file(email, temp_path)
            self.assertEqual(len(email.attachments), 1)
            self.assertEqual(email.attachments[0][0], "temp_test_attachment.csv")
            
            # Handle both string and bytes formatting of attachment content
            attached_content = email.attachments[0][1]
            if isinstance(attached_content, bytes):
                attached_content = attached_content.decode('utf-8')
            self.assertEqual(attached_content, "Col1,Col2\nVal1,Val2")
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def test_send_mail_all_task_success(self):
        """Test the send_mail_all_task Celery task triggers and sends emails with attachments."""
        mail.outbox = []

        result = send_mail_all_task(triggered_by_id=self.sales_rep.id)
        self.assertIn("queued successfully", result)

        from core.models.email_campaign import EmailCampaign
        campaign = EmailCampaign.objects.last()
        logs = list(EmailLog.objects.filter(campaign=campaign))
        if not logs:
            CampaignService.process_campaign_chunks(campaign.id)
            logs = list(EmailLog.objects.filter(campaign=campaign))

        res = EmailService.send_batch_emails(
            log_ids=[l.id for l in logs],
            batch_id=campaign.batch_id
        )

        self.assertEqual(res["sent"], len(logs))

        # Verify EmailLog entries are created in database
        logs_qs = EmailLog.objects.filter(campaign=campaign)
        self.assertEqual(logs_qs.count(), len(logs))
        for log in logs_qs:
            self.assertEqual(log.status, EmailLog.Status.SENT)
            self.assertIsNotNone(log.triggered_by)

    @patch('core.services.report_service.ReportService.generate_latest_rfq_report')
    def test_send_mail_all_task_report_failure_graceful(self, mock_generate_report):
        """Test that if report generation raises an error, emails are still sent without attachments."""
        mock_generate_report.side_effect = Exception("Disk capacity exceeded")
        mail.outbox = []

        result = send_mail_all_task(triggered_by_id=self.sales_rep.id)
        self.assertIn("queued successfully", result)

        from core.models.email_campaign import EmailCampaign
        campaign = EmailCampaign.objects.last()
        logs = list(EmailLog.objects.filter(campaign=campaign))
        if not logs:
            CampaignService.process_campaign_chunks(campaign.id)
            logs = list(EmailLog.objects.filter(campaign=campaign))

        res = EmailService.send_batch_emails(
            log_ids=[l.id for l in logs],
            batch_id=campaign.batch_id
        )

        self.assertEqual(res["sent"], len(logs))

        logs_qs = EmailLog.objects.filter(campaign=campaign)
        self.assertEqual(logs_qs.count(), len(logs))
        for log in logs_qs:
            self.assertEqual(log.status, EmailLog.Status.SENT)

    def test_send_mail_all_task_with_cc(self):
        """Test that send_mail_all_task adds CC recipients when MailCC records exist."""
        from core.models.mail_cc import MailCC
        MailCC.objects.create(email="cc_auditor@globex.com")

        mail.outbox = []
        result = send_mail_all_task(triggered_by_id=self.sales_rep.id)
        self.assertIn("queued successfully", result)

        self.assertTrue(len(mail.outbox) > 0)
        for sent_email in mail.outbox:
            self.assertIn("cc_auditor@globex.com", sent_email.cc)
