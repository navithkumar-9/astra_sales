from django.core.management.base import BaseCommand
from core.services.customer_normalization import standardize_customers_in_db


class Command(BaseCommand):
    help = "Normalize customer names, fix spelling typos, and merge duplicate customer records safely."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview customer renames and merges without modifying the database.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        mode = "DRY-RUN" if dry_run else "APPLIED"
        summary = standardize_customers_in_db(dry_run=dry_run)

        self.stdout.write(self.style.NOTICE(
            f"[{mode}] Scanned={summary['total_scanned']}, "
            f"Renamed={len(summary['renamed'])}, "
            f"Merged={len(summary['merged'])}, "
            f"EnquiriesReassigned={summary['enquiries_reassigned']}"
        ))

        for item in summary["renamed"]:
            self.stdout.write(
                f"  RENAME id={item['id']} ({item['enquiries']} enqs): "
                f"{item['from_name']!r} -> {item['to_name']!r}"
            )

        for item in summary["merged"]:
            self.stdout.write(
                f"  MERGE id={item['from_id']} ({item['from_name']!r}, {item['enquiries']} enqs) "
                f"-> id={item['to_id']} ({item['to_name']!r})"
            )

        self.stdout.write(self.style.SUCCESS(f"Customer standardization finished ({mode})."))
