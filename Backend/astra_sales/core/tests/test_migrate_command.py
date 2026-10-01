from unittest.mock import MagicMock, patch
from django.test import TestCase
from django.core.management import call_command
from core.management.commands.migrate import heal_token_blacklist_state


class MigrateCommandTestCase(TestCase):
    def test_heal_early_return_when_completed(self):
        """When 0013 is already applied, heal_token_blacklist_state should do nothing."""
        mock_connection = MagicMock()
        mock_recorder = MagicMock()
        mock_recorder.has_table.return_value = True
        mock_recorder.applied_migrations.return_value = {
            ("token_blacklist", "0013_alter_blacklistedtoken_options_and_more"): MagicMock()
        }

        with patch("django.db.migrations.recorder.MigrationRecorder", return_value=mock_recorder):
            heal_token_blacklist_state(mock_connection)

        # Should not inspect cursor or execute any DROP / INSERT statements
        mock_connection.cursor.assert_not_called()

    def test_heal_resets_incomplete_empty_tables(self):
        """When token_blacklist is incomplete with 0 data, it should drop partial tables and clear records."""
        mock_connection = MagicMock()
        mock_connection.vendor = "mysql"
        mock_recorder = MagicMock()
        mock_recorder.has_table.return_value = True
        mock_recorder.applied_migrations.return_value = {
            ("token_blacklist", "0001_initial"): MagicMock()
        }

        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = [0]  # count = 0 (no data)
        mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connection.introspection.table_names.return_value = [
            "token_blacklist_outstandingtoken",
            "token_blacklist_blacklistedtoken",
        ]

        with patch("django.db.migrations.recorder.MigrationRecorder", return_value=mock_recorder):
            heal_token_blacklist_state(mock_connection)

        # Verify DROP TABLE and DELETE FROM django_migrations were executed
        executed_sqls = [call_args[0][0] for call_args in mock_cursor.execute.call_args_list]
        self.assertTrue(any("DROP TABLE IF EXISTS token_blacklist_outstandingtoken;" in sql for sql in executed_sqls))
        self.assertTrue(any("DELETE FROM django_migrations WHERE app = 'token_blacklist';" in sql for sql in executed_sqls))

    def test_heal_fakes_0002_when_data_exists_and_column_present(self):
        """When data exists and jti_hex column is physically present, record 0002 as applied."""
        mock_connection = MagicMock()
        mock_connection.vendor = "mysql"
        mock_recorder = MagicMock()
        mock_recorder.has_table.return_value = True
        mock_recorder.applied_migrations.return_value = {
            ("token_blacklist", "0001_initial"): MagicMock()
        }

        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = [5]  # count = 5 (data exists)
        mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connection.introspection.table_names.return_value = [
            "token_blacklist_outstandingtoken"
        ]
        mock_col = MagicMock()
        mock_col.name = "jti_hex"
        mock_connection.introspection.get_table_description.return_value = [mock_col]

        with patch("django.db.migrations.recorder.MigrationRecorder", return_value=mock_recorder):
            heal_token_blacklist_state(mock_connection)

        mock_recorder.record_applied.assert_called_once_with(
            "token_blacklist", "0002_outstandingtoken_jti_hex"
        )

    def test_migrate_command_runs_cleanly(self):
        """Verify calling migrate via Django's call_command completes successfully."""
        call_command("migrate", verbosity=0)
