import logging
from django.core.management.base import BaseCommand
from core.tasks.mail_tasks import auto_trigger_mail_report_task, execute_auto_trigger_mail_report

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Trigger or verify the business-day automated CRM mail report."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Send even on holidays/Sundays or if today's auto report already completed.",
        )
        parser.add_argument(
            "--require-window",
            action="store_true",
            help="Enforce the configured 09:00 Asia/Kolkata scheduled window check.",
        )
        parser.add_argument(
            "--financial-year",
            type=str,
            default=None,
            help="Optional financial year code (e.g. 2026-27).",
        )
        parser.add_argument(
            "--async",
            dest="run_async",
            action="store_true",
            help="Enqueue task via Celery broker instead of executing inline.",
        )

    def handle(self, *args, **options):
        force = options["force"]
        require_window = options["require_window"]
        fy = options["financial_year"]

        if options["run_async"]:
            async_res = auto_trigger_mail_report_task.delay(
                force=force,
                financial_year=fy,
                require_after_schedule_time=require_window,
            )
            logger.info("CLI enqueued auto_trigger_mail_report_task id=%s force=%s require_window=%s fy=%s", async_res.id, force, require_window, fy)
            self.stdout.write(self.style.SUCCESS(f"Enqueued auto_trigger_mail_report_task id={async_res.id}"))
            return

        logger.info("CLI executing inline auto mail report: force=%s require_window=%s fy=%s", force, require_window, fy)
        result = execute_auto_trigger_mail_report(
            force=force,
            financial_year=fy,
            require_after_schedule_time=require_window,
        )
        if result.get("success"):
            self.stdout.write(self.style.SUCCESS(result.get("message", "Triggered.")))
        else:
            self.stdout.write(self.style.WARNING(result.get("message", "Skipped.")))
