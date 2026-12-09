import os
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from typing import Iterable, List, Optional, Set, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_CRON_TIMEZONE = "Asia/Kolkata"
ZONEINFO_DIR = Path("/usr/share/zoneinfo")


def build_auto_mail_cron_times(
    hour: int,
    minute: int,
    catchup_offsets: Iterable[int] = (0, 5, 15),
    workdays: Iterable[int] = (1, 2, 3, 4, 5, 6),
) -> List[Tuple[int, int, str]]:
    """Compute (minute, hour, dow) slots with midnight/weekday rollover support."""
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


def parse_dow_set(dow_expr: str) -> Set[int]:
    """Parse cron day-of-week expression (0=Sun, 1=Mon..6=Sat) into integer set."""
    days: Set[int] = set()
    for part in str(dow_expr).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            for d in range(int(start_s), int(end_s) + 1):
                days.add(d % 7)
        else:
            days.add(int(part) % 7)
    return days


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


def get_schedule_timezone(tz_name: str = DEFAULT_CRON_TIMEZONE):
    """Resolve configured schedule timezone with safe fixed +05:30 IST fallback."""
    resolved_name, _ = resolve_zoneinfo_path(tz_name)
    try:
        return ZoneInfo(resolved_name)
    except ZoneInfoNotFoundError:
        if resolved_name in ("Asia/Kolkata", "Asia/Calcutta", "IST"):
            return dt_timezone(timedelta(hours=5, minutes=30), name="IST")
        return dt_timezone.utc


def parse_test_at(test_at: str, tzinfo) -> Optional[datetime]:
    raw = (test_at or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.strptime(raw, fmt).replace(tzinfo=tzinfo)
        except ValueError:
            continue
    return None


def resolve_test_target(
    *,
    now: datetime,
    test_delay_minutes: int = 0,
    test_at: str = "",
) -> Optional[datetime]:
    explicit = parse_test_at(test_at, now.tzinfo)
    if explicit is not None:
        if explicit > now:
            return explicit
        if (now - explicit) <= timedelta(minutes=30):
            return now + timedelta(minutes=1)
        return None
    if test_delay_minutes > 0:
        return now + timedelta(minutes=int(test_delay_minutes))
    return None


def env_int(name: str, default: int, minimum: Optional[int] = None) -> int:
    raw = os.getenv(name, str(default)).strip() or str(default)
    val = int(raw)
    return max(minimum, val) if minimum is not None else val
