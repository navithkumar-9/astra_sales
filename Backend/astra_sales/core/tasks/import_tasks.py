import logging
from celery import shared_task
from django.db import close_old_connections
from core.models.import_job import ImportJob
from core.services.importer.import_service import ImportService
from core.services.export.notifications.database_notifier import DatabaseNotificationService

logger = logging.getLogger(__name__)


def execute_import_job_task(job_id: int):
    close_old_connections()
    notifier = DatabaseNotificationService()

    try:
        logger.info("Starting background import task for job #%s", job_id)
        job = ImportService.execute_import_job(job_id)

        if job.status == "COMPLETED":
            notifier.notify_success(
                job.user,
                f"Import job #{job_id} ({job.entity_type}) completed successfully: {job.success_count} records imported.",
                f"/api/imports/{job_id}/status/"
            )
        elif job.status == "PARTIAL":
            notifier.notify_success(
                job.user,
                f"Import job #{job_id} completed with warnings: {job.success_count} imported, {job.error_count} skipped.",
                f"/api/imports/{job_id}/status/"
            )
        else:
            notifier.notify_failure(
                job.user,
                f"Import job #{job_id} failed: {job.error_count} errors.",
                "Review error log for details."
            )

        return f"Import job #{job_id} finished with status '{job.status}' ({job.success_count} success, {job.error_count} errors)."

    except Exception as exc:
        logger.exception("Import task crashed for job #%s", job_id)
        try:
            job = ImportJob.objects.get(id=job_id)
            if job.status not in ("COMPLETED", "PARTIAL", "FAILED"):
                job.status = "FAILED"
                job.error_log = job.error_log or []
                job.error_log.append({
                    "row": 0,
                    "error": f"Fatal processing error: {str(exc)}",
                    "data": {},
                })
                job.save(update_fields=["status", "error_log"])
            notifier.notify_failure(
                job.user,
                f"Import job #{job_id} encountered an unexpected error.",
                str(exc)
            )
        except Exception:
            pass
        raise exc
    finally:
        close_old_connections()


@shared_task(bind=True, queue="default", max_retries=1)
def run_import_task(self, job_id: int):
    return execute_import_job_task(job_id)
