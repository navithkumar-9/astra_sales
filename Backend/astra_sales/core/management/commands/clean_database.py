"""
Django management command to drop legacy tables, wipe application data,
re-create default system users, and clear cache.

Usage:
    python manage.py clean_database --confirm
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.core.cache import cache
from core.models.user import User, RoleChoices

LEGACY_TABLES_TO_DROP = [
    'astra_admin_table_1',
    'astra_customer_name_table_1',
    'astra_division_table_1',
    'astra_fg_type_table_1',
    'astra_issue_table_1',
    'astra_rfq_type_table_1',
    'astra_sales_rep_table_1',
    'astra_sales_table_1',
    'astra_sbu_table_1',
    'astra_user_table_1',
    'booking_table',
    'currency_converter_table',
    'customer_name_table',
    'defect_category_table',
    'demo_mail_table',
    'diameter_data',
    'engineers',
    'fg_category_name_table',
    'files',
    'gpn_insert',
    'inspector_name_table',
    'iqc_confirmation_table',
    'job_updates',
    'jobs',
    'operator_name_table',
    'project_management_add_category_table',
    'project_management_category_table',
    'project_management_customer_data_table',
    'project_management_table',
    'quality_defect_table',
    'quality_defect_table_ext',
    'quality_ppm_table',
    'quality_ppm_table_ext',
    'rfq_tracker_table',
    'scm_po_report_table',
    'send_mail_table',
    'supervisor_name_table',
    'tbl_image',
    'tpn_table',
    'token_blacklist_blacklistedtoken',
    'token_blacklist_outstandingtoken',
]

KEEP_TABLES = {'django_migrations', 'django_content_type', 'auth_permission'}

DEFAULT_USERS = [
    ('superadmin', RoleChoices.SUPERADMIN, 'Super Admin', True, True),
    ('admin', RoleChoices.ADMIN, 'Admin User', True, False),
    ('rfqtracker', RoleChoices.RFQ_TRACKER, 'RFQ Tracker User', False, False),
    ('salesrep', RoleChoices.SALES_REP, 'Sales Representative', False, False),
]


class Command(BaseCommand):
    help = "Drop legacy tables, wipe all application data, and recreate default system accounts."

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm wiping the database and deleting legacy tables.',
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            raise CommandError("You must specify --confirm to wipe the database.")

        self.stdout.write(self.style.WARNING("Starting database clean & purge..."))

        with connection.cursor() as cursor:
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

            # 1. Drop legacy & obsolete tables
            dropped_count = 0
            for table in LEGACY_TABLES_TO_DROP:
                cursor.execute(f"DROP TABLE IF EXISTS `{table}`;")
                dropped_count += 1
            self.stdout.write(self.style.SUCCESS(f"  ✓ Dropped {dropped_count} legacy/obsolete tables."))

            # 2. Truncate remaining application tables (except KEEP_TABLES)
            cursor.execute("SHOW TABLES;")
            tables = [t[0] for t in cursor.fetchall()]
            truncated_count = 0
            for table in tables:
                if table not in KEEP_TABLES:
                    cursor.execute(f"TRUNCATE TABLE `{table}`;")
                    truncated_count += 1

            # 3. Clean django_migrations for removed apps
            cursor.execute("DELETE FROM django_migrations WHERE app = 'token_blacklist';")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
            self.stdout.write(self.style.SUCCESS(f"  ✓ Truncated {truncated_count} application tables."))

        # 4. Re-create default system users
        self.stdout.write("  --- Creating Default Users ---")
        for uname, urole, dname, is_staff, is_superuser in DEFAULT_USERS:
            u = User.objects.create(
                username=uname,
                role=urole,
                name=dname,
                is_active=True,
                is_staff=is_staff,
                is_superuser=is_superuser,
            )
            u.set_password('admin@123')
            u.save()
            self.stdout.write(self.style.SUCCESS(f"  ✓ Created user: {uname} ({urole})"))

        # 5. Flush cache
        try:
            cache.clear()
            self.stdout.write(self.style.SUCCESS("  ✓ Application cache cleared."))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"  ⚠ Cache clear warning: {e}"))

        self.stdout.write(self.style.SUCCESS("\n🎉 Database clean & purge completed successfully!"))
