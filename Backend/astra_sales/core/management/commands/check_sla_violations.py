import logging
from django.core.management.base import BaseCommand
from core.tasks.sla_tasks import check_sla_violations

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Run SLA violation check and record activity warnings."

    def handle(self, *args, **options):
        result = check_sla_violations()
        logger.info("CLI SLA check complete: %s", result)
        self.stdout.write(self.style.SUCCESS(result))
