import argparse
import os
import re
import shlex
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from typing import Iterable, List, Mapping, Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_CRON_TIMEZONE = "Asia/Kolkata"
ZONEINFO_DIR = Path("/usr/share/zoneinfo")
_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SKIP_ENV_KEYS = frozenset({"UID", "EUID", "PPID", "PWD", "OLDPWD", "SHLVL", "_"})


def build_auto_mail_cron_times(
    hour: int,
    minute: int,
    catchup_offsets: Iterable[int] = (0, 5, 15),
    workdays: Iterable[int] = (1, 2, 3, 4, 5, 6),
) -> List[Tuple[int, int, str]]:
    """Compute (minute, hour, dow) cron entries with midnight/weekday rollover support."""
    base_hour = int(hour) % 24
    base_minute = int(minute) % 60
    base_total = (base_hour * 60) + base_minute
    base_days = list(workdays)

    entries: List[Tuple[int, int, str]] = []
    seen = set()
    for offset in catchup_offsets:
        total = base_total + int(offset)
        day_shift, rem_minutes = divmod(total, 1440)
        entry_hour, entry_minute = divmod(rem_minutes, 60)
        shifted_days = sorted({(day + day_shift) % 7 for day in base_days})
        dow_expr = _format_dow(shifted_days)
        item = (entry_minute, entry_hour, dow_expr)
        if item not in seen:
            seen.add(item)
            entries.append(item)
    return entries


def _format_dow(days: List[int]) -> str:
    if days == [1, 2, 3, 4, 5, 6]:
        return "1-6"
    return ",".join(str(d) for d in days)


def _get_tzinfo(tz_name: str):
    resolved_name, _ = resolve_zoneinfo_path(tz_name)
    try:
        return ZoneInfo(resolved_name)
    except ZoneInfoNotFoundError:
        return dt_timezone(timedelta(hours=5, minutes=30), name="IST")


def _parse_test_at(test_at: str, tzinfo) -> Optional[datetime]:
    raw = (test_at or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M"):
        try:
            parsed = datetime.strptime(raw, fmt)
            return parsed.replace(tzinfo=tzinfo)
        except ValueError:
            continue
    return None


def _resolve_test_target(
    *,
    now: datetime,
    test_delay_minutes: int = 0,
    test_at: str = "",
) -> Optional[datetime]:
    explicit = _parse_test_at(test_at, now.tzinfo)
    if explicit is not None:
        if explicit > now:
            return explicit
        if (now - explicit) <= timedelta(minutes=30):
            return now + timedelta(minutes=1)
        return None
    if test_delay_minutes > 0:
        return now + timedelta(minutes=int(test_delay_minutes))
    return None


def render_crontab_content(
    hour: int = 9,
    minute: int = 0,
    runner_path: str = "/app/cron/run_cron_job.sh",
    include_sla: bool = True,
    test_delay_minutes: int = 0,
    test_at: str = "",
    now: Optional[datetime] = None,
    tz_name: str = DEFAULT_CRON_TIMEZONE,
) -> str:
    """Render an /etc/cron.d file running jobs as container user 'astra' via gosu."""
    lines = [
        "SHELL=/bin/bash",
        "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "",
    ]
    for entry_minute, entry_hour, dow_expr in build_auto_mail_cron_times(hour=hour, minute=minute):
        lines.append(
            f"{entry_minute} {entry_hour} * * {dow_expr} root "
            f"gosu astra {runner_path} python manage.py trigger_auto_mail --require-window"
        )
    ref_now = now if now is not None else datetime.now(_get_tzinfo(tz_name))
    target = _resolve_test_target(now=ref_now, test_delay_minutes=test_delay_minutes, test_at=test_at)
    if target is not None:
        lines.append(
            f"{target.minute} {target.hour} {target.day} {target.month} * root "
            f"gosu astra {runner_path} python manage.py trigger_auto_mail --force"
        )
    if include_sla:
        lines.append(
            f"*/30 * * * * root gosu astra {runner_path} python manage.py check_sla_violations"
        )
    lines.append("")
    return "\n".join(lines)


def serialize_env_exports(environ: Optional[Mapping[str, str]] = None) -> str:
    """Serialize runtime environment variables into safely quoted bash export statements."""
    source = os.environ if environ is None else environ
    lines: List[str] = []
    for key in sorted(source.keys()):
        if key in _SKIP_ENV_KEYS or not _ENV_NAME_RE.match(key):
            continue
        lines.append(f"export {key}={shlex.quote(str(source[key]))}")
    lines.append("")
    return "\n".join(lines)


def resolve_zoneinfo_path(
    tz_name: str,
    zoneinfo_root: Path = ZONEINFO_DIR,
) -> Tuple[str, Path]:
    """Validate tz_name inside zoneinfo_root without path traversal, falling back to IST."""
    candidate = (tz_name or DEFAULT_CRON_TIMEZONE).strip()
    root_resolved = zoneinfo_root.resolve()
    for name in (candidate, DEFAULT_CRON_TIMEZONE):
        if not name or name.startswith("/") or ".." in name.split("/"):
            continue
        target = (zoneinfo_root / name).resolve()
        try:
            target.relative_to(root_resolved)
        except ValueError:
            continue
        if target.is_file():
            return name, target
    return DEFAULT_CRON_TIMEZONE, zoneinfo_root / DEFAULT_CRON_TIMEZONE


def sync_system_timezone(
    tz_name: str,
    zoneinfo_root: Path = ZONEINFO_DIR,
    localtime_path: Path = Path("/etc/localtime"),
    timezone_file: Path = Path("/etc/timezone"),
) -> str:
    """Point /etc/localtime and /etc/timezone at the configured zoneinfo file."""
    resolved_name, zone_file = resolve_zoneinfo_path(tz_name, zoneinfo_root=zoneinfo_root)
    if zone_file.is_file():
        if localtime_path.is_symlink() or localtime_path.exists():
            localtime_path.unlink()
        localtime_path.symlink_to(zone_file)
        timezone_file.write_text(f"{resolved_name}\n", encoding="utf-8")
    return resolved_name


def _write_text_file(path: Path, content: str, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    os.chmod(path, mode)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Configure in-container cron schedule and runtime environment.")
    parser.add_argument("--write-env", type=Path, help="Output path for exported runtime env file.")
    parser.add_argument("--write-crontab", type=Path, help="Output path for /etc/cron.d crontab file.")
    parser.add_argument("--sync-timezone", action="store_true", help="Sync /etc/localtime with CELERY_TIMEZONE.")
    args = parser.parse_args(argv)

    tz_name = os.getenv("CELERY_TIMEZONE", DEFAULT_CRON_TIMEZONE)
    if args.sync_timezone:
        tz_name = sync_system_timezone(tz_name)

    if args.write_env:
        _write_text_file(args.write_env, serialize_env_exports(), mode=0o600)

    if args.write_crontab:
        hour = int(os.getenv("AUTO_MAIL_REPORT_HOUR", "9").strip() or "9")
        minute = int(os.getenv("AUTO_MAIL_REPORT_MINUTE", "0").strip() or "0")
        test_delay = max(0, int(os.getenv("AUTO_MAIL_TEST_DELAY_MINUTES", "0").strip() or "0"))
        test_at = os.getenv("AUTO_MAIL_TEST_AT", "").strip()
        ref_now = datetime.now(_get_tzinfo(tz_name))
        _write_text_file(
            args.write_crontab,
            render_crontab_content(
                hour=hour,
                minute=minute,
                test_delay_minutes=test_delay,
                test_at=test_at,
                now=ref_now,
                tz_name=tz_name,
            ),
            mode=0o644,
        )
        target = _resolve_test_target(now=ref_now, test_delay_minutes=test_delay, test_at=test_at)
        if target is not None:
            print(
                f"Scheduled post-start verification mail at "
                f"{target.strftime('%Y-%m-%d %H:%M:00 %Z')} ({tz_name})."
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
