from datetime import date
from django.test import TestCase
from django.core import mail
from rest_framework.test import APIClient
from rest_framework import status
from core.models.user import User, RoleChoices
from core.models.mail import Mail
from core.models.mail_cc import MailCC
from core.models.official_holiday import OfficialHoliday
from core.models.email_campaign import EmailCampaign
from core.models.enquiry import Enquiry
from core.models.sbu import SBU
from core.models.division import Division
from core.models.fg import FG
from core.models.rfq import RFQ
from core.models.customer import Customer
from core.services.holiday_service import HolidayService
from core.tasks.mail_tasks import (
    execute_auto_trigger_mail_report,
    auto_trigger_mail_report_task,
)


class HolidayServiceTestCase(TestCase):
    def test_sunday_is_not_business_day(self):
        sunday = date(2026, 11, 29)
        self.assertFalse(HolidayService.is_business_day(sunday))
        self.assertEqual(HolidayService.get_holiday_name(sunday), "Sunday")

    def test_monday_to_saturday_are_business_days(self):
        monday = date(2026, 11, 23)
        saturday = date(2026, 11, 28)
        self.assertTrue(HolidayService.is_business_day(monday))
        self.assertIsNone(HolidayService.get_holiday_name(monday))
        self.assertTrue(HolidayService.is_business_day(saturday))
        self.assertIsNone(HolidayService.get_holiday_name(saturday))

    def test_official_holiday_is_not_business_day(self):
        holiday_date = date(2026, 11, 24)
        OfficialHoliday.objects.create(name="Diwali", date=holiday_date)
        self.assertFalse(HolidayService.is_business_day(holiday_date))
        self.assertEqual(HolidayService.get_holiday_name(holiday_date), "Diwali")


class AutoTriggerMailReportTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="adminuser",
            password="testpassword123",
            role=RoleChoices.SUPERADMIN,
        )
        self.sbu = SBU.objects.create(name="Test SBU")
        self.division = Division.objects.create(name="Test Division")
        self.customer = Customer.objects.create(name="Test Customer")
        self.rfq_type = RFQ.objects.create(name="Standard RFQ")
        self.fg_type = FG.objects.create(fg_type="Standard FG")
        self.enquiry = Enquiry.objects.create(
            project_number="PRJ-2026-001",
            rfq_date=date(2026, 11, 25),
            rfq_no="RFQ-2026-001",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Test Project",
            division=self.division,
            rfq_due_date=date(2026, 11, 30),
            rfq_due_time="17:00:00",
            rfq_assign_date=date(2026, 11, 25),
            rfq_type=self.rfq_type,
            fg_type=self.fg_type,
            sales_rep=self.user,
            status=Enquiry.StatusChoices.QUOTE_SUBMITTED,
            quote_value=500000.00,
        )
        Mail.objects.create(email="notify@test.com")
        MailCC.objects.create(email="cc@test.com")

    def test_auto_report_skips_on_sunday(self):
        sunday = date(2026, 11, 29)
        result = execute_auto_trigger_mail_report(target_date=sunday)
        self.assertTrue(result.get("skipped"))
        self.assertEqual(result.get("reason"), "Sunday")
        self.assertEqual(len(mail.outbox), 0)

    def test_auto_report_skips_on_official_holiday(self):
        holiday_date = date(2026, 11, 26)
        OfficialHoliday.objects.create(name="State Holiday", date=holiday_date)
        result = execute_auto_trigger_mail_report(target_date=holiday_date)
        self.assertTrue(result.get("skipped"))
        self.assertEqual(result.get("reason"), "State Holiday")
        self.assertEqual(len(mail.outbox), 0)

    def test_auto_report_executes_on_business_day_with_cc(self):
        target_date = date(2026, 11, 25)
        result = execute_auto_trigger_mail_report(target_date=target_date)
        self.assertFalse(result.get("skipped"))
        self.assertTrue(result.get("success"))
        self.assertEqual(len(mail.outbox), 1)
        sent_email = mail.outbox[0]
        self.assertEqual(sent_email.to, ["notify@test.com"])
        self.assertEqual(sent_email.cc, ["cc@test.com"])
        self.assertTrue(len(sent_email.attachments) >= 1)

        campaign = EmailCampaign.objects.get(name__startswith="Auto Business Day Report - 25-11-2026")
        self.assertEqual(campaign.status, EmailCampaign.Status.COMPLETED)
        self.assertEqual(campaign.total_recipients, 1)

    def test_auto_report_idempotency_prevents_duplicates(self):
        target_date = date(2026, 11, 25)
        first_result = execute_auto_trigger_mail_report(target_date=target_date)
        self.assertTrue(first_result.get("success"))
        self.assertEqual(len(mail.outbox), 1)

        second_result = execute_auto_trigger_mail_report(target_date=target_date)
        self.assertTrue(second_result.get("skipped"))
        self.assertIn("Already executed", second_result.get("reason"))
        self.assertEqual(len(mail.outbox), 1)

    def test_force_flag_bypasses_holiday_and_idempotency(self):
        holiday_date = date(2026, 11, 26)
        OfficialHoliday.objects.create(name="Festival", date=holiday_date)

        result = execute_auto_trigger_mail_report(force=True, target_date=holiday_date)
        self.assertTrue(result.get("success"))
        self.assertEqual(len(mail.outbox), 1)

    def test_auto_report_handles_no_recipients(self):
        Mail.objects.all().delete()
        target_date = date(2026, 11, 25)
        result = execute_auto_trigger_mail_report(target_date=target_date)
        self.assertTrue(result.get("skipped"))
        self.assertEqual(result.get("reason"), "No notification email recipients configured in Mail model")
        self.assertEqual(len(mail.outbox), 0)

    def test_auto_and_manual_reports_match_subject_fy_and_payload(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from unittest.mock import patch
        from core.tasks.mail_tasks import execute_send_mail_all_task

        Enquiry.objects.create(
            project_number="PRJ-OLD-FY-001",
            rfq_date=date(2025, 11, 1),
            rfq_no="RFQ-OLD-001",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Prior FY Project",
            division=self.division,
            rfq_due_date=date(2025, 11, 10),
            rfq_due_time="17:00:00",
            rfq_assign_date=date(2025, 11, 1),
            rfq_type=self.rfq_type,
            fg_type=self.fg_type,
            sales_rep=self.user,
            status=Enquiry.StatusChoices.PENDING_ENGG,
            quote_value=100000.00,
        )
        pending_current = Enquiry.objects.create(
            project_number="PRJ-CURR-FY-001",
            rfq_date=date(2026, 11, 25),
            rfq_no="RFQ-CURR-001",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Current FY Project",
            division=self.division,
            rfq_due_date=date(2026, 12, 15),
            rfq_due_time="17:00:00",
            rfq_assign_date=date(2026, 11, 25),
            rfq_type=self.rfq_type,
            fg_type=self.fg_type,
            sales_rep=self.user,
            status=Enquiry.StatusChoices.PENDING_ENGG,
            quote_value=250000.00,
        )

        mock_now_utc = datetime(2026, 12, 9, 3, 30, 0, tzinfo=ZoneInfo("UTC"))
        with patch("core.tasks.mail_tasks.timezone.now", return_value=mock_now_utc):
            auto_res = execute_auto_trigger_mail_report()
            manual_res = execute_send_mail_all_task(financial_year="2026-27")

        self.assertTrue(auto_res["success"])
        self.assertIn("queued successfully", manual_res)
        self.assertEqual(len(mail.outbox), 2)

        auto_msg, manual_msg = mail.outbox[0], mail.outbox[1]
        self.assertEqual(auto_msg.subject, "RFQ Update (FY 2026-27) - 09-12-2026")
        self.assertEqual(auto_msg.subject, manual_msg.subject)
        self.assertEqual(auto_msg.body, manual_msg.body)
        self.assertEqual(auto_msg.attachments, manual_msg.attachments)
        self.assertIn(pending_current.project_number, auto_msg.body)
        self.assertNotIn("PRJ-OLD-FY-001", auto_msg.body)
        self.assertEqual(auto_msg.attachments[0][0], "Daily-Tracker-FY2026-27-09-12-2026.csv")


class OfficialHolidayAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username="admin",
            password="adminpassword123",
            role=RoleChoices.SUPERADMIN,
        )
        self.client.force_authenticate(user=self.admin)

    def test_create_and_list_official_holiday(self):
        response = self.client.post("/api/official-holidays/", {
            "name": "New Year Day",
            "date": "2027-01-01",
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(OfficialHoliday.objects.count(), 1)

        list_response = self.client.get("/api/official-holidays/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        data = list_response.data.get("data") if "data" in list_response.data else list_response.data
        if isinstance(data, dict) and "results" in data:
            results = data["results"]
        else:
            results = data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "New Year Day")

    def test_update_official_holiday(self):
        holiday = OfficialHoliday.objects.create(name="Old Name", date=date(2027, 5, 1))
        response = self.client.put(f"/api/official-holidays/{holiday.id}/", {
            "name": "May Day",
            "date": "2027-05-01",
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        holiday.refresh_from_db()
        self.assertEqual(holiday.name, "May Day")

    def test_delete_official_holiday(self):
        holiday = OfficialHoliday.objects.create(name="To Delete", date=date(2027, 8, 15))
        response = self.client.delete(f"/api/official-holidays/{holiday.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(OfficialHoliday.objects.count(), 0)


class AutoMailScheduleTimezoneTestCase(TestCase):
    def setUp(self):
        Mail.objects.create(email="ops@example.com")

    def test_celery_beat_schedule_targets_9am_ist_mon_to_sat(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from celery.schedules import crontab
        from django.conf import settings
        from astra_sales.celery import app

        self.assertEqual(settings.CELERY_TIMEZONE, "Asia/Kolkata")
        entry = settings.CELERY_BEAT_SCHEDULE["auto-trigger-business-day-mail-report"]
        self.assertEqual(entry["task"], "core.tasks.mail_tasks.auto_trigger_mail_report_task")
        self.assertEqual(
            settings.CELERY_TASK_ROUTES["core.tasks.mail_tasks.auto_trigger_mail_report_task"],
            {"queue": "default", "routing_key": "default"},
        )

        ist = ZoneInfo("Asia/Kolkata")
        # Evaluate the configured beat schedule entry itself using app.now in IST
        sched = entry["schedule"]
        def eval_due(now_ist, last_ist):
            bound = crontab(
                hour=sched._orig_hour,
                minute=sched._orig_minute,
                day_of_week=sched._orig_day_of_week,
                nowfun=lambda: now_ist.astimezone(app.timezone),
                app=app,
            )
            return bound.is_due(last_ist.astimezone(app.timezone))

        due_before, next_sec = eval_due(
            datetime(2026, 12, 7, 8, 59, 59, tzinfo=ist),
            datetime(2026, 12, 5, 9, 0, 1, tzinfo=ist),
        )
        self.assertFalse(due_before)
        self.assertAlmostEqual(next_sec, 1.0, delta=1.5)

        due_at_nine, _ = eval_due(
            datetime(2026, 12, 7, 9, 0, 1, tzinfo=ist),
            datetime(2026, 12, 5, 9, 0, 1, tzinfo=ist),
        )
        self.assertTrue(due_at_nine)

        due_sunday, _ = eval_due(
            datetime(2026, 12, 6, 9, 0, 1, tzinfo=ist),
            datetime(2026, 12, 5, 9, 0, 1, tzinfo=ist),
        )
        self.assertFalse(due_sunday)

    def test_auto_trigger_uses_ist_date_and_timestamp(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from unittest.mock import patch
        from django.core import mail
        from core.models.email_campaign import EmailCampaign

        # 03:30 UTC on Monday Dec 7, 2026 == 09:00 AM IST on Dec 7, 2026
        mock_now_utc = datetime(2026, 12, 7, 3, 30, 0, tzinfo=ZoneInfo("UTC"))
        with patch("core.tasks.mail_tasks.timezone.now", return_value=mock_now_utc):
            result = execute_auto_trigger_mail_report()

        self.assertTrue(result["success"])
        self.assertEqual(len(mail.outbox), 1)
        campaign = EmailCampaign.objects.get(pk=result["campaign_id"])
        self.assertEqual(campaign.name, "Auto Business Day Report - 07-12-2026 09:00")
        self.assertEqual(campaign.status, EmailCampaign.Status.COMPLETED)

    def test_catchup_schedule_config_and_window_enforcement(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from unittest.mock import patch
        from django.conf import settings
        from django.core import mail

        self.assertEqual(settings.CELERY_TASK_DEFAULT_ROUTING_KEY, "default")
        self.assertIn("catchup-business-day-mail-report", settings.CELERY_BEAT_SCHEDULE)
        catchup_entry = settings.CELERY_BEAT_SCHEDULE["catchup-business-day-mail-report"]
        self.assertEqual(catchup_entry["task"], "core.tasks.mail_tasks.auto_trigger_mail_report_task")
        self.assertEqual(catchup_entry["schedule"], float(settings.AUTO_MAIL_CATCHUP_INTERVAL_SECONDS))
        self.assertEqual(catchup_entry["kwargs"], {"require_after_schedule_time": True})
        self.assertEqual(
            settings.CELERY_TASK_ROUTES["core.tasks.sla_tasks.check_sla_violations"],
            {"queue": "default", "routing_key": "default"},
        )

        # Before 09:00 IST -> catchup skips (02:59 UTC == 08:29 IST on Monday Dec 7)
        before_window_utc = datetime(2026, 12, 7, 2, 59, 0, tzinfo=ZoneInfo("UTC"))
        with patch("core.tasks.mail_tasks.timezone.now", return_value=before_window_utc):
            early = execute_auto_trigger_mail_report(require_after_schedule_time=True)
        self.assertTrue(early["skipped"])
        self.assertEqual(early["reason"], "Before scheduled window")
        self.assertEqual(len(mail.outbox), 0)

        # After 09:00 IST -> catchup delivers once, second tick is skipped as duplicate
        after_window_utc = datetime(2026, 12, 7, 6, 0, 0, tzinfo=ZoneInfo("UTC"))
        with patch("core.tasks.mail_tasks.timezone.now", return_value=after_window_utc):
            sent = execute_auto_trigger_mail_report(require_after_schedule_time=True)
            dup = execute_auto_trigger_mail_report(require_after_schedule_time=True)
        self.assertTrue(sent["success"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(dup["skipped"])
        self.assertIn("Already executed", dup["reason"])

    def test_distributed_lock_prevents_concurrent_duplicate_dispatch(self):
        from django.core.cache import cache
        from django.core import mail

        target_date = date(2026, 12, 8)
        lock_key = f"lock:auto_mail_report:{target_date.isoformat()}"
        cache.set(lock_key, "other-worker", timeout=60)
        try:
            res = execute_auto_trigger_mail_report(target_date=target_date)
        finally:
            cache.delete(lock_key)

        self.assertTrue(res["skipped"])
        self.assertEqual(res["reason"], "Concurrent lock active")
        self.assertEqual(len(mail.outbox), 0)

    def test_settings_env_urls_have_no_trailing_cr_or_whitespace(self):
        from django.conf import settings

        for val in (
            settings.REDIS_URL,
            settings.CELERY_BROKER_URL,
            settings.CELERY_RESULT_BACKEND,
            settings.CELERY_TIMEZONE,
        ):
            self.assertEqual(val, val.strip())
            self.assertNotIn("\r", val)
            self.assertNotIn("\n", val)

    def test_business_timezone_fallback_when_zoneinfo_missing(self):
        from datetime import datetime, timezone as dt_timezone
        from zoneinfo import ZoneInfoNotFoundError
        from unittest.mock import patch
        from core.services.email_service import EmailService

        with patch("core.services.email_service.ZoneInfo", side_effect=ZoneInfoNotFoundError("missing")):
            tz = EmailService.get_business_timezone()
            self.assertEqual(datetime(2026, 12, 8, 9, 0, tzinfo=dt_timezone.utc).astimezone(tz).hour, 14)

    def test_report_storage_fallback_on_permission_error(self):
        import os
        import tempfile
        from unittest.mock import patch
        from core.services.export.storage.local_storage import LocalStorageProvider
        from core.services.report_service import ReportService

        with tempfile.TemporaryDirectory() as tmp_dir:
            fallback = LocalStorageProvider(base_dir=os.path.join(tmp_dir, "astra_exports"))
            with patch("core.services.report_service.LocalStorageProvider", side_effect=[PermissionError("ro"), fallback]):
                provider = ReportService._create_storage_provider()
            self.assertTrue(provider.base_dir.endswith("astra_exports"))

    def test_docker_files_have_tzdata_and_lf_line_endings(self):
        from pathlib import Path
        from django.conf import settings

        backend_root = Path(settings.BASE_DIR)
        for rel in ("requirements.txt", "Dockerfile", "entrypoint.sh"):
            raw = (backend_root / rel).read_bytes()
            self.assertNotIn(b"\r", raw, f"CR byte found in {rel}")
        reqs_txt = (backend_root / "requirements.txt").read_text()
        self.assertIn("tzdata", reqs_txt)
        self.assertIn("celery[redis]", reqs_txt)
        self.assertIn("packaging", reqs_txt)
        self.assertIn("python-dateutil", reqs_txt)
        dockerfile_txt = (backend_root / "Dockerfile").read_text()
        self.assertIn("tzdata", dockerfile_txt)
        self.assertIn("gosu", dockerfile_txt)
        self.assertNotIn("cron\n", dockerfile_txt)

    def test_root_logs_folder_and_auto_mail_file_logging(self):
        import logging
        import tempfile
        from pathlib import Path
        from django.conf import settings
        from astra_sales.celery import _attach_rotating_log_handler, _mask_broker_url

        repo_root = Path(settings.BASE_DIR).parent.parent
        self.assertTrue((repo_root / "logs").is_dir())
        self.assertTrue((repo_root / "logs" / ".gitkeep").is_file())

        self.assertEqual(
            _mask_broker_url("amqp://secret:pass@rabbitmq:5672//"),
            "amqp://***@rabbitmq:5672//",
        )
        self.assertEqual(
            _mask_broker_url("redis://redis:6379/2"),
            "redis://redis:6379/2",
        )

        with tempfile.TemporaryDirectory() as tmp_log_dir:
            test_logger = logging.getLogger("test.auto_mail.file_handler")
            test_logger.handlers.clear()
            test_logger.setLevel(logging.INFO)
            test_logger.propagate = False
            try:
                with self.settings(AUTO_MAIL_LOG_DIR=Path(tmp_log_dir)):
                    _attach_rotating_log_handler(test_logger, "auto_mail.log")
                    _attach_rotating_log_handler(test_logger, "auto_mail.log")
                self.assertEqual(len(test_logger.handlers), 1)
                test_logger.info("auto-mail verification log line")
                for h in test_logger.handlers:
                    h.flush()
                log_file = Path(tmp_log_dir) / "auto_mail.log"
                self.assertTrue(log_file.is_file())
                self.assertIn("auto-mail verification log line", log_file.read_text(encoding="utf-8"))
            finally:
                for h in list(test_logger.handlers):
                    h.close()
                    test_logger.removeHandler(h)

    def test_compose_and_entrypoint_configure_internal_cron_without_beat(self):
        from pathlib import Path
        from django.conf import settings

        repo_root = Path(settings.BASE_DIR).parent.parent
        for compose_file in ("docker-compose.yml", "docker-compose.prod.yml"):
            txt = (repo_root / compose_file).read_text(encoding="utf-8")
            self.assertNotIn("celery_beat:", txt)

        entrypoint_txt = (Path(settings.BASE_DIR) / "entrypoint.sh").read_text(encoding="utf-8")
        self.assertIn("should_start_internal_cron", entrypoint_txt)
        self.assertIn("start_internal_scheduler", entrypoint_txt)
        self.assertIn("astra_sales.cron_scheduler", entrypoint_txt)

    def test_cron_config_schedule_helpers_and_timezone_safety(self):
        import tempfile
        from datetime import datetime
        from pathlib import Path
        from unittest.mock import patch
        from zoneinfo import ZoneInfo
        from django.core.management import call_command
        from astra_sales.cron_config import (
            build_auto_mail_cron_times,
            parse_dow_set,
            resolve_test_target,
            resolve_zoneinfo_path,
        )

        self.assertEqual(
            build_auto_mail_cron_times(9, 0),
            [(0, 9, "1-6"), (5, 9, "1-6"), (15, 9, "1-6")],
        )
        self.assertEqual(
            build_auto_mail_cron_times(8, 55),
            [(55, 8, "1-6"), (0, 9, "1-6"), (10, 9, "1-6")],
        )
        self.assertEqual(parse_dow_set("1-6"), {1, 2, 3, 4, 5, 6})

        ist = ZoneInfo("Asia/Kolkata")
        self.assertEqual(
            resolve_test_target(now=datetime(2026, 12, 9, 12, 12, tzinfo=ist), test_delay_minutes=3),
            datetime(2026, 12, 9, 12, 15, tzinfo=ist),
        )
        self.assertIsNone(
            resolve_test_target(now=datetime(2026, 12, 10, 9, 0, tzinfo=ist), test_at="2026-12-09T12:05")
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            zone_root = Path(tmp_dir) / "zoneinfo"
            (zone_root / "Asia").mkdir(parents=True)
            (zone_root / "Asia" / "Kolkata").write_text("IST", encoding="utf-8")
            name, path = resolve_zoneinfo_path("../../etc/passwd", zoneinfo_root=zone_root)
            self.assertEqual(name, "Asia/Kolkata")
            self.assertEqual(path, (zone_root / "Asia" / "Kolkata").resolve())

        with patch("core.management.commands.check_sla_violations.check_sla_violations", return_value="SLA ok") as mock_sla:
            call_command("check_sla_violations")
            mock_sla.assert_called_once()

    def test_python_cron_scheduler_daily_catchup_post_start_test_and_sla(self):
        from datetime import datetime
        from pathlib import Path
        from zoneinfo import ZoneInfo
        from django.conf import settings
        from astra_sales.cron_scheduler import CronScheduler

        ist = ZoneInfo("Asia/Kolkata")
        calls = []

        def fake_runner(args):
            calls.append(list(args))
            return (0, "delivered")

        sched = CronScheduler(
            app_dir=Path(settings.BASE_DIR),
            startup_now=datetime(2026, 12, 7, 8, 59, tzinfo=ist),
            test_delay_minutes=0,
            runner=fake_runner,
        )
        self.assertEqual(sched.step(datetime(2026, 12, 7, 8, 59, tzinfo=ist)), [])
        sched.step(datetime(2026, 12, 7, 9, 0, 5, tzinfo=ist))
        self.assertEqual(calls, [["trigger_auto_mail", "--require-window"], ["check_sla_violations"]])

        # Catch-up at 09:05 / 09:15 skips spawning once day is completed; 09:30 runs SLA only.
        sched.step(datetime(2026, 12, 7, 9, 5, tzinfo=ist))
        sched.step(datetime(2026, 12, 7, 9, 30, tzinfo=ist))
        self.assertEqual(calls[-1], ["check_sla_violations"])
        self.assertEqual(sum(1 for c in calls if c[0] == "trigger_auto_mail"), 1)

        # Sunday skips daily report completely.
        calls.clear()
        sched.step(datetime(2026, 12, 13, 9, 0, tzinfo=ist))
        self.assertEqual(calls, [["check_sla_violations"]])

        # Transient failure triggers retry after 180s catchup interval.
        retry_calls = []
        outcomes = iter([(1, "SMTP timeout"), (0, "delivered")])

        def flaky_runner(args):
            retry_calls.append(list(args))
            if args[0] == "trigger_auto_mail":
                return next(outcomes)
            return (0, "SLA ok")

        retry_sched = CronScheduler(
            app_dir=Path(settings.BASE_DIR),
            startup_now=datetime(2026, 12, 8, 8, 59, tzinfo=ist),
            catchup_interval_seconds=180,
            runner=flaky_runner,
        )
        retry_sched.step(datetime(2026, 12, 8, 9, 0, tzinfo=ist))
        retry_sched.step(datetime(2026, 12, 8, 9, 3, tzinfo=ist))
        self.assertEqual(
            [c for c in retry_calls if c[0] == "trigger_auto_mail"],
            [["trigger_auto_mail", "--require-window"], ["trigger_auto_mail", "--require-window"]],
        )

        # Post-start explicit test trigger fires cleanly at configured time (12:43 IST today).
        test_calls = []
        target_sched = CronScheduler(
            app_dir=Path(settings.BASE_DIR),
            startup_now=datetime(2026, 12, 9, 12, 41, tzinfo=ist),
            test_at="2026-12-09T12:43",
            runner=lambda args: test_calls.append(list(args)) or (0, "delivered"),
        )
        target_sched.step(datetime(2026, 12, 9, 12, 41, 10, tzinfo=ist))
        self.assertEqual(test_calls, [])
        target_sched.step(datetime(2026, 12, 9, 12, 43, 2, tzinfo=ist))
        target_sched.step(datetime(2026, 12, 9, 12, 44, 2, tzinfo=ist))
        self.assertEqual(test_calls, [["trigger_auto_mail", "--force"]])

        env_txt = (Path(settings.BASE_DIR).parent.parent / ".env.docker").read_text(encoding="utf-8")
        self.assertIn("CELERY_TIMEZONE=Asia/Kolkata", env_txt)
        self.assertIn("AUTO_MAIL_REPORT_HOUR=9", env_txt)
        self.assertIn("AUTO_MAIL_REPORT_MINUTE=0", env_txt)
        self.assertIn("AUTO_MAIL_TEST_DELAY_MINUTES=0", env_txt)
        self.assertRegex(env_txt, r"(?m)^AUTO_MAIL_TEST_AT=\s*$")

    def test_permanent_vs_transient_smtp_failure_and_pre_campaign_error_logging(self):
        from smtplib import SMTPAuthenticationError, SMTPServerDisconnected
        from unittest.mock import patch
        from celery.exceptions import Retry
        from core.models.email_campaign import EmailCampaign
        from core.models.email_log import EmailLog

        self.assertNotIn("SMTPException", str(auto_trigger_mail_report_task.autoretry_for))

        with patch(
            "core.services.email_service.EmailMessage.send",
            side_effect=SMTPAuthenticationError(535, b"5.7.8 Authentication failed"),
        ):
            with self.assertRaises(RuntimeError):
                auto_trigger_mail_report_task.apply(
                    kwargs={"target_date": date(2026, 12, 9)},
                    throw=True,
                )

        failed_campaign = EmailCampaign.objects.get(
            name__startswith="Auto Business Day Report - 09-12-2026"
        )
        self.assertEqual(failed_campaign.status, EmailCampaign.Status.FAILED)
        self.assertTrue(
            EmailLog.objects.filter(
                campaign=failed_campaign,
                status=EmailLog.Status.FAILED,
                is_transient_failure=False,
            ).exists()
        )

        with patch(
            "core.services.email_service.EmailMessage.send",
            side_effect=SMTPServerDisconnected("Temporary disconnect"),
        ), patch.object(
            auto_trigger_mail_report_task,
            "retry",
            side_effect=Retry("Retrying transient error"),
        ) as mock_retry:
            with self.assertRaises(Retry):
                auto_trigger_mail_report_task.apply(
                    kwargs={"target_date": date(2026, 12, 11)},
                    throw=True,
                )
            self.assertEqual(mock_retry.call_count, 1)

        with patch(
            "core.tasks.mail_tasks.EmailService.compose_crm_report_body",
            side_effect=ValueError("broken template context"),
        ), self.assertLogs("core.tasks.mail_tasks", level="ERROR") as log_ctx:
            with self.assertRaises(ValueError):
                execute_auto_trigger_mail_report(target_date=date(2026, 12, 10))
        self.assertTrue(
            any("before campaign creation" in line for line in log_ctx.output)
        )


