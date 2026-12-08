import logging
import socket
import time
import uuid
from smtplib import (
    SMTPException,
    SMTPResponseException,
    SMTPServerDisconnected,
    SMTPConnectError,
    SMTPHeloError,
    SMTPAuthenticationError,
)
from typing import List, Optional, Tuple, Dict, Any
from datetime import timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.core.mail import get_connection, EmailMessage
from django.template.loader import render_to_string
from django.utils import timezone

from core.models.email_log import EmailLog
from core.models.mail import Mail
from core.services.dashboard_service import DashboardService
from core.services.cache_service import CacheService
from core.services.template_service import TemplateService
from core.models.enquiry import Enquiry
from core.services.financial_year_service import FinancialYearService
from core.models.mail_cc import MailCC
from core.services.attachment_service import AttachmentService
from core.services.workflow_engine import WorkflowEngine

logger = logging.getLogger(__name__)

DEFAULT_BATCH_SIZE = 50
BATCH_SLEEP_SECONDS = 1.0


class EmailService:
    """
    Core Email Delivery Service.
    Handles connection pooling, SMTP error classification (transient vs permanent),
    header injection prevention, bulk database status updates, and logging telemetry.
    Follows Single Responsibility Principle (SRP) and Open/Closed Principle (OCP).
    """

    @staticmethod
    def get_business_timezone():
        """Resolve configured business timezone with safe fixed-offset IST fallback if OS tzdata is absent."""
        tz_name = (getattr(settings, "CELERY_TIMEZONE", "Asia/Kolkata") or "Asia/Kolkata").strip()
        try:
            return ZoneInfo(tz_name)
        except ZoneInfoNotFoundError:
            if tz_name in ("Asia/Kolkata", "Asia/Calcutta", "IST"):
                return dt_timezone(timedelta(hours=5, minutes=30), name="IST")
            logger.warning("Timezone '%s' not found in system zoneinfo; falling back to UTC.", tz_name)
            return dt_timezone.utc

    @staticmethod
    def generate_batch_id() -> str:
        """Generate a unique batch ID for grouping email logs."""
        return uuid.uuid4().hex

    @staticmethod
    def is_transient_error(exc: Exception) -> bool:
        """
        Classify if an exception is transient (retryable) or permanent (non-retryable).
        Transient errors: 4xx SMTP codes, socket timeouts, connection reset, temporary network issues.
        Permanent errors: 5xx SMTP codes (550 User Unknown, 554 Invalid Recipient), authentication errors.
        """
        if isinstance(exc, (SMTPAuthenticationError, SMTPHeloError)):
            return False

        if isinstance(exc, SMTPResponseException):
            code = getattr(exc, "smtp_code", 0)
            if 500 <= code < 600:
                return False
            if 400 <= code < 500:
                return True

        if isinstance(exc, (SMTPServerDisconnected, SMTPConnectError, socket.timeout, ConnectionResetError, TimeoutError)):
            return True

        if isinstance(exc, SMTPException):
            return True

        if isinstance(exc, (socket.error, ConnectionError, TimeoutError, OSError)):
            return True

        return False

    @classmethod
    def compose_crm_report_body(cls, financial_year: Optional[str] = None, use_cache: bool = True) -> str:
        """
        Compile the CRM KPI report HTML body.
        Uses cached dashboard stats when available to avoid database load unless use_cache=False.
        Filters summary KPIs and open RFQ status according to the requested financial year.
        """

        stats = CacheService.get_dashboard_stats(fy=financial_year) if use_cache else None
        if not stats:
            stats = DashboardService.calculate_stats(financial_year=financial_year)
            CacheService.set_dashboard_stats(stats, fy=financial_year)

        kpis = stats.get("kpis", {})
        if not kpis.get("quoted90Days"):
            quoted_total = kpis.get("quotedTotal", 0)
            quoted_active = kpis.get("quotedActive", kpis.get("totalQuotedRecords", 0))
            quoted_90 = kpis.get("quoted90Count", kpis.get("quotedOver90", 0))
            kpis["quoted90Days"] = f"{quoted_total}/{quoted_active}/{quoted_90}"

        enquiries = Enquiry.objects.filter(status__in=WorkflowEngine.PENDING_STATUSES).order_by("-created_at").select_related(
            "customer", "sbu", "division", "rfq_type", "fg_type", "sales_rep"
        )
        if financial_year and financial_year.lower() != 'all':
            enquiries = FinancialYearService.apply_fy_filter(enquiries, financial_year)

        if financial_year and financial_year.lower() != 'all':
            start_date, end_date = FinancialYearService.get_fy_date_range(financial_year)
            fy_label = f"FY {financial_year}"
            if start_date and end_date:
                fy_note = f"Displaying data for Financial Year {financial_year} ({start_date.strftime('%d %B %Y')} to {end_date.strftime('%d %B %Y')})."
            else:
                fy_note = f"Displaying data for Financial Year {financial_year}."
        else:
            fy_label = "All Financial Years"
            fy_note = "Displaying data across all Financial Years."

        business_tz = cls.get_business_timezone()
        context = {
            "kpis": kpis,
            "current_date": timezone.localtime(timezone.now(), business_tz).strftime("%d-%m-%Y"),
            "enquiries": enquiries,
            "financial_year": financial_year,
            "fy_label": fy_label,
            "fy_note": fy_note,
        }
        return render_to_string("emails/crm_report.html", context)

    @staticmethod
    def get_all_recipient_emails() -> List[str]:
        """
        Retrieve all active email recipients using streaming iterator() for memory efficiency.
        """
        return list(
            Mail.objects.values_list("email", flat=True).iterator(chunk_size=500)
        )

    @staticmethod
    def get_all_cc_emails() -> List[str]:
        """
        Retrieve all active CC email addresses using streaming iterator() for memory efficiency.
        """
        return list(
            MailCC.objects.values_list("email", flat=True).iterator(chunk_size=500)
        )

    @classmethod
    def send_single_email(
        cls,
        recipient_email: str,
        subject: str,
        body_html: str,
        body_text: str = "",
        triggered_by_id: Optional[int] = None,
        campaign_id: Optional[int] = None,
        attachments: Optional[List[str]] = None,
        connection=None,
    ) -> EmailLog:
        """
        Send a single transactional email.
        Sanitizes headers to prevent header injection attacks.
        Returns the updated EmailLog record.
        """
        clean_subject = TemplateService.sanitize_header_value(subject)
        clean_recipient = TemplateService.sanitize_header_value(recipient_email)
        from_email = settings.DEFAULT_FROM_EMAIL or "no-reply@astracrm.com"
        batch_id = cls.generate_batch_id()

        log_entry = EmailLog.objects.create(
            recipient_email=clean_recipient,
            subject=clean_subject,
            status=EmailLog.Status.SENDING,
            triggered_by_id=triggered_by_id,
            campaign_id=campaign_id,
            batch_id=batch_id,
            started_at=timezone.now(),
        )

        close_connection = False
        if connection is None:
            connection = get_connection(fail_silently=False, timeout=getattr(settings, "EMAIL_TIMEOUT", 15))
            connection.open()
            close_connection = True

        start_time = time.time()
        try:
            msg = EmailMessage(
                subject=clean_subject,
                body=body_html or body_text,
                from_email=from_email,
                to=[clean_recipient],
                connection=connection,
            )
            msg.content_subtype = "html" if body_html else "plain"

            if attachments:
                for attach_path in attachments:
                    try:
                        AttachmentService.attach_file(msg, attach_path)
                    except Exception as ae:
                        logger.error(f"Failed to attach {attach_path}: {ae}")

            msg.send(fail_silently=False)

            duration_ms = int((time.time() - start_time) * 1000)
            log_entry.status = EmailLog.Status.SENT
            log_entry.sent_at = timezone.now()
            log_entry.completed_at = timezone.now()
            log_entry.processing_duration_ms = duration_ms
            log_entry.provider_message_id = f"smtp-{uuid.uuid4().hex[:12]}"
            log_entry.save(update_fields=["status", "sent_at", "completed_at", "processing_duration_ms", "provider_message_id", "updated_at"])

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            is_transient = cls.is_transient_error(e)
            log_entry.status = EmailLog.Status.FAILED
            log_entry.is_transient_failure = is_transient
            log_entry.failure_reason = str(e)[:1000]
            log_entry.completed_at = timezone.now()
            log_entry.processing_duration_ms = duration_ms
            log_entry.save(update_fields=["status", "is_transient_failure", "failure_reason", "completed_at", "processing_duration_ms", "updated_at"])
            logger.error(f"Failed to send email to {clean_recipient} (transient={is_transient}): {e}")
            raise
        finally:
            if close_connection:
                try:
                    connection.close()
                except Exception:
                    pass

        return log_entry

    @classmethod
    def send_batch_emails(
        cls,
        log_ids: List[int],
        batch_id: str,
        attachments: Optional[List[str]] = None,
        cc_emails: Optional[List[str]] = None,
    ) -> Dict[str, int]:
        """
        Process a batch of pre-created EmailLog objects using SMTP connection pooling.
        Optimized with bulk database updates (0 N+1 query overhead).
        Optionally attaches CC recipients to each outbound message.
        """
        logs = list(EmailLog.objects.filter(id__in=log_ids).select_related("campaign", "triggered_by"))
        if not logs:
            return {"sent": 0, "failed": 0}

        if cc_emails is None:
            cc_emails = cls.get_all_cc_emails()

        from_email = settings.DEFAULT_FROM_EMAIL or "no-reply@astracrm.com"
        sent_count = 0
        failed_count = 0

        timeout = getattr(settings, "EMAIL_TIMEOUT", 15)
        connection = get_connection(fail_silently=False, timeout=timeout)

        logs_to_update = []
        preloaded_attachments = []
        if attachments:
            for attach_path in attachments:
                try:
                    preloaded_attachments.append(AttachmentService.load_attachment(attach_path))
                except Exception as ae:
                    logger.error(f"Failed to load attachment {attach_path}: {ae}")
        fallback_body = None

        try:
            connection.open()
            for log in logs:
                log.started_at = timezone.now()
                log.status = EmailLog.Status.SENDING
                start_time = time.time()

                try:
                    clean_subject = TemplateService.sanitize_header_value(log.subject)
                    clean_recipient = TemplateService.sanitize_header_value(log.recipient_email)
                    clean_cc = [
                        TemplateService.sanitize_header_value(c)
                        for c in (cc_emails or [])
                        if c and str(c).strip().lower() != clean_recipient.strip().lower()
                    ]

                    if log.campaign and log.campaign.body_html:
                        body = log.campaign.body_html
                    else:
                        if fallback_body is None:
                            fallback_body = cls.compose_crm_report_body()
                        body = fallback_body

                    msg = EmailMessage(
                        subject=clean_subject,
                        body=body,
                        from_email=from_email,
                        to=[clean_recipient],
                        cc=clean_cc,
                        connection=connection,
                    )
                    msg.content_subtype = "html"

                    for filename, content, mime in preloaded_attachments:
                        msg.attach(filename, content, mime)

                    msg.send(fail_silently=False)

                    duration_ms = int((time.time() - start_time) * 1000)
                    log.status = EmailLog.Status.SENT
                    log.sent_at = timezone.now()
                    log.completed_at = timezone.now()
                    log.processing_duration_ms = duration_ms
                    log.provider_message_id = f"smtp-{uuid.uuid4().hex[:12]}"
                    sent_count += 1

                except Exception as e:
                    duration_ms = int((time.time() - start_time) * 1000)
                    is_transient = cls.is_transient_error(e)
                    log.status = EmailLog.Status.FAILED
                    log.is_transient_failure = is_transient
                    log.failure_reason = str(e)[:1000]
                    log.completed_at = timezone.now()
                    log.processing_duration_ms = duration_ms
                    log.retry_count += 1
                    failed_count += 1
                    logger.warning(f"Batch email send failure for {log.recipient_email} (transient={is_transient}): {e}")
                    try:
                        connection.close()
                    except Exception:
                        pass
                    try:
                        connection.open()
                    except Exception:
                        pass

                logs_to_update.append(log)

        finally:
            try:
                connection.close()
            except Exception:
                pass

        if logs_to_update:
            EmailLog.objects.bulk_update(
                logs_to_update,
                fields=[
                    "status",
                    "started_at",
                    "sent_at",
                    "completed_at",
                    "processing_duration_ms",
                    "provider_message_id",
                    "is_transient_failure",
                    "failure_reason",
                    "retry_count",
                    "updated_at",
                ],
                batch_size=500,
            )

        logger.info(f"Batch {batch_id} execution finished: sent={sent_count}, failed={failed_count}")
        return {"sent": sent_count, "failed": failed_count}
