from .celery import app as celery_app

# ─────────────────────────────────────────────────────────────────────────────
# MySQL Operations Compatibility Patch:
# When MySQL tables (such as django_migrations or tables imported via CSV)
# have VARCHAR/string storage for datetime fields, Django's default MySQL
# DatabaseOperations.convert_datetimefield_value raises:
#   AttributeError: 'str' object has no attribute 'utcoffset'
# This patch ensures strings are cleanly parsed into datetime objects before tz conversion.
# ─────────────────────────────────────────────────────────────────────────────
from django.utils import timezone
from django.utils.dateparse import parse_datetime, parse_date
from datetime import datetime as dt_class
from django.db.backends.mysql.operations import DatabaseOperations

def _safe_convert_datetimefield_value(self, value, expression, connection):
    if value is not None:
        if isinstance(value, str):
            parsed = parse_datetime(value)
            if parsed is None:
                d = parse_date(value)
                if d is not None:
                    parsed = dt_class.combine(d, dt_class.min.time())
                else:
                    try:
                        from dateutil import parser
                        parsed = parser.parse(value)
                    except Exception:
                        pass
            value = parsed
        if value is not None and not timezone.is_aware(value):
            value = timezone.make_aware(value, self.connection.timezone)
    return value

DatabaseOperations.convert_datetimefield_value = _safe_convert_datetimefield_value

__all__ = ('celery_app',)
