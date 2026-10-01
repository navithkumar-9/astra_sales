"""
Custom migrate command that wraps Django's built-in migrate to provide
self-healing pre-migration checks for inconsistent schema states
(such as token_blacklist duplicate column / race conditions in MySQL).
"""
import logging
from django.core.management.commands.migrate import Command as MigrateCommand
from django.db import connections

logger = logging.getLogger(__name__)


def heal_token_blacklist_state(connection):
    """
    Detects and repairs inconsistent migration states for token_blacklist.
    If token_blacklist tables exist but migrations are incomplete (e.g., failed
    at 0002_outstandingtoken_jti_hex due to concurrent migration execution),
    resets partial tables/records so all 13 migrations can run cleanly.
    """
    try:
        from django.db.migrations.recorder import MigrationRecorder
        recorder = MigrationRecorder(connection)
        if not recorder.has_table():
            return

        applied = recorder.applied_migrations()
        if ("token_blacklist", "0013_alter_blacklistedtoken_options_and_more") in applied:
            # token_blacklist is already completely and cleanly migrated
            return

        with connection.cursor() as cursor:
            tables = connection.introspection.table_names(cursor)
            has_outstanding = "token_blacklist_outstandingtoken" in tables
            has_blacklisted = "token_blacklist_blacklistedtoken" in tables

            if not has_outstanding and not has_blacklisted:
                return

            # Check if there is actual data in token_blacklist_outstandingtoken
            has_data = False
            if has_outstanding:
                try:
                    cursor.execute("SELECT COUNT(*) FROM token_blacklist_outstandingtoken")
                    has_data = cursor.fetchone()[0] > 0
                except Exception:
                    has_data = False

            if not has_data:
                # Safe to reset incomplete tables and let all migrations run cleanly
                if connection.vendor == "mysql":
                    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
                cursor.execute("DROP TABLE IF EXISTS token_blacklist_blacklistedtoken;")
                cursor.execute("DROP TABLE IF EXISTS token_blacklist_outstandingtoken;")
                cursor.execute("DELETE FROM django_migrations WHERE app = 'token_blacklist';")
                if connection.vendor == "mysql":
                    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
                print("[Migration Self-Healing] Reset incomplete token_blacklist tables for clean migration.")
            else:
                # Data exists: check if jti_hex column is physically present
                columns = [
                    c.name
                    for c in connection.introspection.get_table_description(
                        cursor, "token_blacklist_outstandingtoken"
                    )
                ]
                if (
                    "jti_hex" in columns
                    and ("token_blacklist", "0002_outstandingtoken_jti_hex") not in applied
                ):
                    recorder.record_applied(
                        "token_blacklist", "0002_outstandingtoken_jti_hex"
                    )
                    print(
                        "[Migration Self-Healing] Recorded 0002_outstandingtoken_jti_hex as applied to avoid duplicate column."
                    )
    except Exception as exc:
        print(f"[Migration Self-Healing] Pre-migration check non-fatal notice: {exc}")


class Command(MigrateCommand):
    """
    Subclassed migrate command with self-healing hooks.
    """

    def handle(self, *args, **options):
        database = options.get("database", "default")
        connection = connections[database]
        heal_token_blacklist_state(connection)
        super().handle(*args, **options)
