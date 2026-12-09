import logging
import os
import uuid
from datetime import time as dt_time, timedelta
from typing import List, Optional
from smtplib import SMTPException
from celery import shared_task
from django.conf import settings
from django.utils import timezone
from django.db import close_old_connections, transaction
from django.core.cache import cache

from core.services.email_service import EmailService
from core.services.campaign_service import CampaignService
from core.services.financial_year_service import FinancialYearService
from core.services.report_service import ReportService
from core.services.holiday_service import HolidayService
from core.models.email_log import EmailLog
from core.models.email_campaign import EmailCampaign
from core.models.user import User

logger = logging.getLogger(__name__)

MAIL_COOLDOWN_CACHE_KEY = "mail_report_cooldown"
MAIL_COOLDOWN_SECONDS = 60


@shared_task(
    name="core.tasks.mail_tasks.send_single_email_task",
    bind=True,
    autoretry_for=(ConnectionError, OSError, TimeoutError),
    retry_backoff=15,
    retry_backoff_max=180,
    retry_jitter=True,
    max_retries=3,
    soft_time_limit=120,
    time_limit=150,
    acks_late=True,
    reject_on_worker_lost=True,
)
def send_single_email_task(
    self,
    recipient_email: str,
    subject: str,
    body_html: str,
    body_text: str = "",
    triggered_by_id: Optional[int] = None,
    campaign_id: Optional[int] = None,
):
    """
    High-priority Celery task for single transactional emails.
    Routed to high_priority queue.
    Retries transient errors only with exponential backoff.
    """
    try:
        log_entry = EmailService.send_single_email(
            recipient_email=recipient_email,
            subject=subject,
            body_html=body_html,
            body_text=body_text,
            triggered_by_id=triggered_by_id,
            campaign_id=campaign_id,
        )
        return f"Successfully sent single email to {recipient_email} log_id={log_entry.id}"
    except Exception as exc:
        if EmailService.is_transient_error(exc) and self.request.retries < self.max_retries:
            logger.warning(f"Transient error sending single email to {recipient_email}. Retrying task...")
            raise self.retry(exc=exc)
        logger.error(f"Permanent or exhausted failure sending email to {recipient_email}: {exc}")
        raise


@shared_task(
    name="core.tasks.mail_tasks.send_email_batch_task",
    bind=True,
    autoretry_for=(ConnectionError, OSError, TimeoutError),
    retry_backoff=30,
    retry_backoff_max=300,
    retry_jitter=True,
    max_retries=3,
    soft_time_limit=300,
    time_limit=360,
    acks_late=True,
    reject_on_worker_lost=True,
)
def send_email_batch_task(self, log_ids: List[int], batch_id: str):
    """
    Bulk worker task processing a chunk of pre-logged email records.
    Uses pooled SMTP connections and bulk DB updates.
    """
    try:
        worker_id = f"worker-{os.getpid()}"
        logger.info(f"Worker {worker_id} processing batch_id={batch_id} with {len(log_ids)} log records.")

        first_log = EmailLog.objects.filter(id__in=log_ids, campaign__isnull=False).select_related("campaign").first()

        attachments = []
        if first_log and first_log.campaign and first_log.campaign.attachment_path:
            attachments.append(first_log.campaign.attachment_path)

        res = EmailService.send_batch_emails(log_ids=log_ids, batch_id=batch_id, attachments=attachments)

        if first_log and first_log.campaign:
            CampaignService.update_campaign_statistics(first_log.campaign.id)

        msg = f"Batch {batch_id} chunk complete: sent={res['sent']}, failed={res['failed']}"
        logger.info(msg)
        return msg

    except Exception as exc:
        if EmailService.is_transient_error(exc) and self.request.retries < self.max_retries:
            logger.warning(f"Transient batch failure for batch_id={batch_id}. Retrying...")
            raise self.retry(exc=exc)
        logger.error(f"Permanent failure for batch_id={batch_id}: {exc}")
        raise


@shared_task(
    name="core.tasks.mail_tasks.dispatch_campaign_task",
    bind=True,
    soft_time_limit=300,
    time_limit=360,
    acks_late=True,
)
def dispatch_campaign_task(self, campaign_id: int):
    """
    Orchestrator task that streams campaign recipients, creates log records in bulk,
    and executes campaign delivery with pooled SMTP connections.
    """
    try:
        logger.info(f"Dispatching campaign_id={campaign_id}")
        result = CampaignService.execute_campaign(campaign_id=campaign_id)
        return f"Campaign {campaign_id} delivered: sent={result['sent']}, failed={result['failed']}"
    except Exception as e:
        logger.exception(f"Failed to dispatch campaign_id={campaign_id}: {e}")
        EmailCampaign.objects.filter(pk=campaign_id).update(status=EmailCampaign.Status.FAILED, updated_at=timezone.now())
        raise


def _resolve_report_fy_and_subject(financial_year, report_date):
    """Default empty/unspecified FY to the active business FY so auto and manual reports match."""
    raw_fy = str(financial_year).strip() if financial_year is not None else ""
    if not raw_fy or raw_fy.lower() == "current":
        effective_fy = FinancialYearService.get_current_fy_code(as_of_date=report_date)
    else:
        effective_fy = FinancialYearService.normalize_fy_code(raw_fy)
    fy_suffix = f" (FY {effective_fy})" if effective_fy and effective_fy.lower() != "all" else ""
    subject = f"RFQ Update{fy_suffix} - {report_date.strftime('%d-%m-%Y')}"
    return effective_fy, fy_suffix, subject


def _dispatch_crm_report_campaign(
    *,
    financial_year,
    subject: str,
    campaign_name: str,
    triggered_by_id: Optional[int],
    recipients: List[str],
    cc_emails: List[str],
    attachment_failure_log: str,
):
    """Build report CSV + summary HTML, create campaign, and dispatch emails."""
    report_path = None
    try:
        report_path = ReportService.generate_latest_rfq_report(financial_year=financial_year)
        logger.info(f"Successfully generated RFQ report: {report_path}")
    except Exception:
        logger.exception(attachment_failure_log)

    body = EmailService.compose_crm_report_body(financial_year=financial_year, use_cache=False)
    campaign = CampaignService.create_campaign(
        name=campaign_name,
        subject=subject,
        body_html=body,
        created_by_id=triggered_by_id,
        attachment_path=report_path or "",
    )
    res = CampaignService.execute_campaign(
        campaign.id, recipient_emails=recipients, cc_emails=cc_emails
    )
    return campaign, res


def execute_send_mail_all_task(triggered_by_id=None, financial_year=None):
    close_old_connections()
    campaign = None
    try:
        batch_id = EmailService.generate_batch_id()
        logger.info(f"Starting mail report task. batch_id={batch_id} financial_year={financial_year}")

        recipients = EmailService.get_all_recipient_emails()
        cc_emails = EmailService.get_all_cc_emails()
        if triggered_by_id:
            trigger_user = User.objects.filter(pk=triggered_by_id).first()
            if trigger_user:
                trigger_email = getattr(trigger_user, "email", None)
                if not trigger_email and "@" in getattr(trigger_user, "username", ""):
                    trigger_email = trigger_user.username
                if trigger_email and trigger_email not in recipients:
                    recipients.append(trigger_email)

        if not recipients:
            logger.info("No registered email addresses found.")
            try:
                cache.delete(MAIL_COOLDOWN_CACHE_KEY)
            except Exception:
                pass
            return "No recipients found."

        now_local = _get_business_now()
        effective_fy, fy_suffix, subject = _resolve_report_fy_and_subject(financial_year, now_local.date())
        campaign_name = f"CRM Report{fy_suffix} - {now_local.strftime('%d-%m-%Y %H:%M')}"

        campaign, res = _dispatch_crm_report_campaign(
            financial_year=effective_fy,
            subject=subject,
            campaign_name=campaign_name,
            triggered_by_id=triggered_by_id,
            recipients=recipients,
            cc_emails=cc_emails,
            attachment_failure_log="Failed to generate RFQ report attachment. Dispatching email summary without attachment.",
        )

        msg = f"Report campaign id={campaign.id} queued successfully: sent={res['sent']}, failed={res['failed']} for {len(recipients)} recipients."
        logger.info(msg)
        return msg

    except Exception:
        logger.exception("Error executing send_mail_all_task")
        if campaign and getattr(campaign, "id", None):
            try:
                EmailCampaign.objects.filter(pk=campaign.id).update(
                    status=EmailCampaign.Status.FAILED,
                    updated_at=timezone.now(),
                )
            except Exception:
                pass
        try:
            cache.delete(MAIL_COOLDOWN_CACHE_KEY)
        except Exception:
            pass
        raise
    finally:
        close_old_connections()


@shared_task(
    name="core.tasks.mail_tasks.send_mail_all_task",
    bind=True,
    autoretry_for=(ConnectionError, OSError, TimeoutError),
    retry_backoff=30,
    retry_backoff_max=300,
    retry_jitter=True,
    max_retries=3,
    soft_time_limit=600,
    time_limit=660,
    acks_late=True,
    reject_on_worker_lost=True,
)
def send_mail_all_task(self=None, triggered_by_id=None, financial_year=None):
    return execute_send_mail_all_task(triggered_by_id=triggered_by_id, financial_year=financial_year)


def _get_business_now():
    return timezone.localtime(timezone.now(), EmailService.get_business_timezone())


def execute_auto_trigger_mail_report(
    force=False,
    financial_year=None,
    target_date=None,
    require_after_schedule_time=False,
):
    close_old_connections()
    now_local = _get_business_now()
    check_date = target_date or now_local.date()
    scheduled_hour = int(getattr(settings, "AUTO_MAIL_REPORT_HOUR", 9))
    scheduled_minute = int(getattr(settings, "AUTO_MAIL_REPORT_MINUTE", 0))
    lock_key = f"lock:auto_mail_report:{check_date.isoformat()}"
    lock_token = None
    acquired = None
    campaign = None

    try:
        logger.info(
            "Checking auto business day mail report: date=%s now_ist=%s force=%s require_after_schedule_time=%s",
            check_date,
            now_local.strftime("%Y-%m-%d %H:%M:%S %Z"),
            force,
            require_after_schedule_time,
        )
        if not force:
            if not HolidayService.is_business_day(check_date):
                holiday_name = HolidayService.get_holiday_name(check_date)
                msg = f"Auto mail report skipped: {check_date} is not a business day ({holiday_name or 'Non-working day'})."
                logger.info(msg)
                return {"success": False, "skipped": True, "reason": holiday_name or "Non-working day", "message": msg}

            if require_after_schedule_time and now_local.time() < dt_time(scheduled_hour, scheduled_minute):
                msg = (
                    f"Auto mail catch-up skipped: current time {now_local.strftime('%H:%M')} is before "
                    f"scheduled {scheduled_hour:02d}:{scheduled_minute:02d} {settings.CELERY_TIMEZONE}."
                )
                logger.info(msg)
                return {"success": False, "skipped": True, "reason": "Before scheduled window", "message": msg}

        lock_token = uuid.uuid4().hex
        try:
            acquired = cache.add(lock_key, lock_token, timeout=720)
        except Exception:
            acquired = None

        if acquired is False:
            msg = f"Auto mail report for {check_date} is currently locked by another worker. Skipping duplicate run."
            logger.info(msg)
            return {"success": False, "skipped": True, "reason": "Concurrent lock active", "message": msg}

        campaign_prefix = f"Auto Business Day Report - {check_date.strftime('%d-%m-%Y')}"
        if not force:
            stale_cutoff = timezone.now() - timedelta(minutes=10)
            with transaction.atomic():
                already_sent = EmailCampaign.objects.select_for_update().filter(
                    name__startswith=campaign_prefix,
                    status=EmailCampaign.Status.COMPLETED,
                ).exists()
                in_flight = EmailCampaign.objects.select_for_update().filter(
                    name__startswith=campaign_prefix,
                    status=EmailCampaign.Status.PROCESSING,
                    updated_at__gte=stale_cutoff,
                ).exists()

            if already_sent or in_flight:
                reason = f"Already executed for date {check_date}" if already_sent else f"In progress for date {check_date}"
                msg = f"Auto mail report for {check_date}: {reason}. Skipping duplicate run."
                logger.info(msg)
                return {"success": False, "skipped": True, "reason": reason, "message": msg}

        recipients = EmailService.get_all_recipient_emails()
        cc_emails = EmailService.get_all_cc_emails()
        if not recipients:
            msg = f"No registered notification recipients in Mail settings for {check_date}. Skipping auto report."
            logger.info(msg)
            return {"success": False, "skipped": True, "reason": "No notification email recipients configured in Mail model", "message": msg}

        effective_fy, _, subject = _resolve_report_fy_and_subject(financial_year, check_date)
        campaign_name = f"{campaign_prefix} {now_local.strftime('%H:%M')}"

        campaign, res = _dispatch_crm_report_campaign(
            financial_year=effective_fy,
            subject=subject,
            campaign_name=campaign_name,
            triggered_by_id=None,
            recipients=recipients,
            cc_emails=cc_emails,
            attachment_failure_log="Failed to generate RFQ report attachment for auto trigger. Dispatching email summary without attachment.",
        )
        if res.get("sent", 0) == 0 and res.get("failed", 0) > 0:
            has_transient_failure = EmailLog.objects.filter(
                campaign=campaign,
                status=EmailLog.Status.FAILED,
                is_transient_failure=True,
            ).exists()
            if has_transient_failure:
                raise SMTPException(
                    f"Campaign id={campaign.id} failed to deliver to all {res['failed']} recipients."
                )
            raise RuntimeError(
                f"Campaign id={campaign.id} permanently failed to deliver to all {res['failed']} recipients."
            )

        msg = f"Auto business day report id={campaign.id} delivered: sent={res['sent']}, failed={res['failed']} for {len(recipients)} recipients with {len(cc_emails)} CCs."
        logger.info(msg)
        return {"success": True, "skipped": False, "campaign_id": campaign.id, "sent": res["sent"], "failed": res["failed"], "message": msg}
    except Exception:
        if campaign and getattr(campaign, "id", None):
            logger.exception(f"Error executing auto_trigger_mail_report for campaign id={campaign.id}")
            EmailCampaign.objects.filter(pk=campaign.id).update(
                status=EmailCampaign.Status.FAILED,
                updated_at=timezone.now(),
            )
        else:
            logger.exception("Error executing auto_trigger_mail_report before campaign creation")
        raise
    finally:
        if acquired and lock_token:
            try:
                if cache.get(lock_key) == lock_token:
                    cache.delete(lock_key)
            except Exception:
                pass
        close_old_connections()


@shared_task(
    name="core.tasks.mail_tasks.auto_trigger_mail_report_task",
    bind=True,
    autoretry_for=(ConnectionError, OSError, TimeoutError),
    retry_backoff=60,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=5,
    soft_time_limit=600,
    time_limit=660,
    acks_late=True,
    reject_on_worker_lost=True,
)
def auto_trigger_mail_report_task(
    self,
    force=False,
    financial_year=None,
    target_date=None,
    require_after_schedule_time=False,
):
    try:
        return execute_auto_trigger_mail_report(
            force=force,
            financial_year=financial_year,
            target_date=target_date,
            require_after_schedule_time=require_after_schedule_time,
        )
    except Exception as exc:
        if EmailService.is_transient_error(exc) and self.request.retries < self.max_retries:
            countdown = min(60 * (2 ** self.request.retries), 600)
            logger.warning(
                f"Transient error in auto_trigger_mail_report_task. Retrying ({self.request.retries + 1}/{self.max_retries}) in {countdown}s..."
            )
            raise self.retry(exc=exc, countdown=countdown)
        raise
