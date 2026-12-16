import fcntl
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
from datetime import date, datetime, time as dt_time
from typing import Callable, Dict, List, Optional, Set, Tuple

from .cron_config import (
    DEFAULT_CRON_TIMEZONE,
    build_auto_mail_cron_times,
    env_int,
    get_schedule_timezone,
    parse_dow_set,
    resolve_test_target,
)

LOCK_FILE_PATH = "/tmp/astra_scheduler.lock"
POLL_INTERVAL_SECONDS = 10.0


def _build_scheduler_logger(app_dir: Path) -> logging.Logger:
    logger = logging.getLogger("astra_sales.cron_scheduler")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    for candidate_dir in (app_dir / "logs", Path("/tmp")):
        try:
            candidate_dir.mkdir(parents=True, exist_ok=True)
            log_path = candidate_dir / "cron.log"
            file_handler = RotatingFileHandler(
                str(log_path),
                maxBytes=10 * 1024 * 1024,
                backupCount=5,
                encoding="utf-8",
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
            break
        except OSError:
            continue

    return logger


def run_django_command(
    command_args: List[str],
    app_dir: Path,
    logger: logging.Logger,
    timeout_seconds: int = 600,
) -> Tuple[int, str]:
    """Execute a manage.py command cleanly as a subprocess inheriting container env."""
    cmd = [sys.executable, "manage.py", *command_args]
    logger.info("Executing scheduled command: %s", " ".join(command_args))
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(app_dir),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        combined = "\n".join(
            part.strip() for part in (proc.stdout, proc.stderr) if part and part.strip()
        )
        if combined:
            for line in combined.splitlines():
                logger.info("  [%s] %s", command_args[0], line)
        if proc.returncode != 0:
            logger.error(
                "Scheduled command '%s' exited with code %s",
                " ".join(command_args),
                proc.returncode,
            )
        else:
            logger.info("Scheduled command '%s' completed.", " ".join(command_args))
        return proc.returncode, combined
    except subprocess.TimeoutExpired:
        logger.error("Scheduled command '%s' timed out after %ss.", " ".join(command_args), timeout_seconds)
        return 124, ""
    except Exception:
        logger.exception("Unexpected error running scheduled command '%s'.", " ".join(command_args))
        return 1, ""


class CronScheduler:
    """Zero-PAM in-container scheduler for auto-mail and periodic SLA checks."""

    def __init__(
        self,
        *,
        app_dir: Path,
        tz_name: str = DEFAULT_CRON_TIMEZONE,
        report_hour: int = 9,
        report_minute: int = 0,
        catchup_interval_seconds: int = 180,
        test_delay_minutes: int = 0,
        test_at: str = "",
        startup_now: Optional[datetime] = None,
        runner: Optional[Callable[[List[str]], Tuple[int, str]]] = None,
        logger: Optional[logging.Logger] = None,
    ):
        self.app_dir = app_dir
        self.tz = get_schedule_timezone(tz_name)
        self.tz_name = tz_name
        self.report_hour = int(report_hour) % 24
        self.report_minute = int(report_minute) % 60
        self.catchup_interval_seconds = max(60, int(catchup_interval_seconds))
        self.logger = logger or _build_scheduler_logger(app_dir)
        self.runner = runner or (lambda args: run_django_command(args, self.app_dir, self.logger))

        boot_now = startup_now if startup_now is not None else datetime.now(self.tz)
        self.test_target = resolve_test_target(
            now=boot_now,
            test_delay_minutes=test_delay_minutes,
            test_at=test_at,
        )
        self.test_fired = False
        self.daily_slots = [
            (entry_minute, entry_hour, parse_dow_set(dow_expr))
            for entry_minute, entry_hour, dow_expr in build_auto_mail_cron_times(
                hour=self.report_hour,
                minute=self.report_minute,
            )
        ]
        self.fired_slots: Set[Tuple[str, Tuple[int, int, int, int, int]]] = set()
        self.last_daily_attempt_at: Optional[datetime] = None
        self.completed_dates: Set[date] = set()

    @staticmethod
    def _cron_dow(now: datetime) -> int:
        return (now.weekday() + 1) % 7

    def _prune_old_state(self, current_date: date) -> None:
        if len(self.fired_slots) > 512:
            today_ymd = (current_date.year, current_date.month, current_date.day)
            self.fired_slots = {
                item for item in self.fired_slots if item[1][:3] == today_ymd
            }
        self.completed_dates = {d for d in self.completed_dates if d >= current_date}

    def step(self, now: Optional[datetime] = None) -> List[Dict[str, object]]:
        current = now if now is not None else datetime.now(self.tz)
        self._prune_old_state(current.date())
        slot_key = (current.year, current.month, current.day, current.hour, current.minute)
        executed: List[Dict[str, object]] = []

        if not self.test_fired and self.test_target is not None and current >= self.test_target:
            self.test_fired = True
            self.last_daily_attempt_at = current
            code, output = self.runner(["trigger_auto_mail", "--force"])
            if code == 0 and "currently locked" not in output.lower():
                self.completed_dates.add(current.date())
            executed.append({"job": "post_start_test", "returncode": code, "output": output})

        cron_dow = self._cron_dow(current)
        run_daily = False
        for entry_minute, entry_hour, dow_set in self.daily_slots:
            if (current.minute, current.hour) == (entry_minute, entry_hour) and cron_dow in dow_set:
                key = ("daily", slot_key)
                if key not in self.fired_slots:
                    self.fired_slots.add(key)
                    run_daily = True
                    break

        pending_post_start_test = self.test_target is not None and not self.test_fired
        if (
            not run_daily
            and not pending_post_start_test
            and current.date() not in self.completed_dates
            and current.weekday() in (0, 1, 2, 3, 4, 5)
            and current.time() >= dt_time(self.report_hour, self.report_minute)
        ):
            if (
                self.last_daily_attempt_at is None
                or self.last_daily_attempt_at.date() != current.date()
                or (current - self.last_daily_attempt_at).total_seconds() >= self.catchup_interval_seconds
            ):
                run_daily = True

        if run_daily and current.date() not in self.completed_dates:
            self.last_daily_attempt_at = current
            code, output = self.runner(["trigger_auto_mail", "--require-window"])
            lower_out = output.lower()
            if code == 0 and "currently locked" not in lower_out:
                self.completed_dates.add(current.date())
            executed.append({"job": "daily_auto_mail", "returncode": code, "output": output})

        if current.minute in (0, 30):
            sla_key = ("sla", slot_key)
            if sla_key not in self.fired_slots:
                self.fired_slots.add(sla_key)
                code, output = self.runner(["check_sla_violations"])
                executed.append({"job": "sla_check", "returncode": code, "output": output})

        return executed


def _acquire_singleton_lock() -> Optional[object]:
    lock_file = open(LOCK_FILE_PATH, "w", encoding="utf-8")
    try:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        lock_file.write(f"{os.getpid()}\n")
        lock_file.flush()
        return lock_file
    except OSError:
        lock_file.close()
        return None


def main() -> int:
    app_dir = Path(__file__).resolve().parent.parent
    tz_name = os.getenv("CELERY_TIMEZONE", DEFAULT_CRON_TIMEZONE).strip() or DEFAULT_CRON_TIMEZONE
    logger = _build_scheduler_logger(app_dir)

    lock_handle = _acquire_singleton_lock()
    if lock_handle is None:
        logger.info("Scheduler lock already held; skipping duplicate instance.")
        return 0

    stop_event = threading.Event()

    def _handle_stop(signum, frame):
        logger.info("Received signal %s; stopping internal scheduler.", signum)
        stop_event.set()

    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    scheduler = CronScheduler(
        app_dir=app_dir,
        tz_name=tz_name,
        report_hour=env_int("AUTO_MAIL_REPORT_HOUR", 9),
        report_minute=env_int("AUTO_MAIL_REPORT_MINUTE", 0),
        catchup_interval_seconds=env_int("AUTO_MAIL_CATCHUP_INTERVAL_SECONDS", 180, minimum=60),
        test_delay_minutes=env_int("AUTO_MAIL_TEST_DELAY_MINUTES", 0, minimum=0),
        test_at=os.getenv("AUTO_MAIL_TEST_AT", "").strip(),
        logger=logger,
    )

    target_desc = (
        scheduler.test_target.strftime("%Y-%m-%d %H:%M:%S %Z")
        if scheduler.test_target is not None
        else "disabled"
    )
    logger.info(
        "Internal scheduler running (pid=%s tz=%s daily=%02d:%02d Mon-Sat catchup=%ss post_start_test=%s)",
        os.getpid(),
        tz_name,
        scheduler.report_hour,
        scheduler.report_minute,
        scheduler.catchup_interval_seconds,
        target_desc,
    )

    try:
        while not stop_event.is_set():
            scheduler.step()
            stop_event.wait(timeout=POLL_INTERVAL_SECONDS)
    finally:
        try:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)
            lock_handle.close()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
