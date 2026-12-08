import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from celery import Celery, signals

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "astra_sales.settings")

app = Celery("astra_sales")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

logger = logging.getLogger(__name__)


def _mask_broker_url(url: str) -> str:
    if not url:
        return ""
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        port = f":{parts.port}" if parts.port else ""
        netloc = f"***@{host}{port}" if parts.username or parts.password else f"{host}{port}"
        return urlunsplit((parts.scheme, netloc, parts.path, "", ""))
    except Exception:
        return "<configured>"


def _attach_rotating_log_handler(target_logger: logging.Logger, filename: str) -> None:
    try:
        from django.conf import settings
    except Exception:
        return
    log_dir = getattr(settings, "AUTO_MAIL_LOG_DIR", None)
    if not log_dir:
        return
    log_path = str(Path(log_dir) / filename)
    for existing in target_logger.handlers:
        if getattr(existing, "baseFilename", None) == log_path:
            return
    try:
        handler = RotatingFileHandler(
            log_path,
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            delay=True,
            encoding="utf-8",
        )
        handler.setFormatter(
            logging.Formatter(
                "[%(asctime)s] [%(levelname)s] [%(name)s:%(lineno)d] %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        target_logger.addHandler(handler)
    except OSError:
        pass


@signals.after_setup_logger.connect
def _configure_celery_file_logger(logger=None, **kwargs):
    if logger is not None:
        _attach_rotating_log_handler(logger, "celery.log")


@signals.after_setup_task_logger.connect
def _configure_celery_task_file_logger(logger=None, **kwargs):
    if logger is not None:
        _attach_rotating_log_handler(logger, "celery.log")
    for mail_logger_name in (
        "core.tasks.mail_tasks",
        "core.services.email_service",
        "core.services.campaign_service",
        "core.services.report_service",
    ):
        _attach_rotating_log_handler(logging.getLogger(mail_logger_name), "auto_mail.log")


def _log_celery_runtime_ready(role: str) -> None:
    try:
        from django.conf import settings
        logger.info(
            "Celery %s initialized: broker=%s timezone=%s daily_schedule=%02d:%02d catchup_interval=%ss log_dir=%s",
            role,
            _mask_broker_url(getattr(settings, "CELERY_BROKER_URL", "")),
            getattr(settings, "CELERY_TIMEZONE", "Asia/Kolkata"),
            int(getattr(settings, "AUTO_MAIL_REPORT_HOUR", 9)),
            int(getattr(settings, "AUTO_MAIL_REPORT_MINUTE", 0)),
            int(getattr(settings, "AUTO_MAIL_CATCHUP_INTERVAL_SECONDS", 180)),
            getattr(settings, "AUTO_MAIL_LOG_DIR", None),
        )
    except Exception:
        logger.exception("Failed logging Celery %s initialization details.", role)


@signals.beat_init.connect
def _on_beat_init(**kwargs):
    _log_celery_runtime_ready("beat")


@signals.worker_ready.connect
def _on_worker_ready(**kwargs):
    _log_celery_runtime_ready("worker")
