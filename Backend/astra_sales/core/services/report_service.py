import logging
import os
import tempfile
from django.utils import timezone
from core.models.enquiry import Enquiry
from core.services.email_service import EmailService
from core.services.export.strategies.csv_strategy import CSVExportStrategy
from core.services.export.storage.local_storage import LocalStorageProvider
from core.services.financial_year_service import FinancialYearService

logger = logging.getLogger(__name__)


class ReportService:
    """
    Dedicated service for generating the latest RFQ performance reports.
    Follows Single Responsibility Principle (SRP) and Open/Closed Principle (OCP).
    """

    @staticmethod
    def _create_storage_provider() -> LocalStorageProvider:
        try:
            provider = LocalStorageProvider()
            probe_path = os.path.join(provider.base_dir, ".write_test")
            with open(probe_path, "wb"):
                pass
            os.remove(probe_path)
            return provider
        except OSError:
            fallback_dir = os.path.join(tempfile.gettempdir(), "astra_exports")
            logger.warning(
                "Configured MEDIA_ROOT exports directory is not writable; using fallback '%s'.",
                fallback_dir,
            )
            return LocalStorageProvider(base_dir=fallback_dir)

    @staticmethod
    def generate_latest_rfq_report(financial_year: str = None) -> str:
        """
        Generates the latest RFQ pipeline report as a CSV file.
        Saves it using the LocalStorageProvider with a daily-tracker style name.
        Supports filtering by financial year.
        
        Returns:
            str: The absolute local file path of the generated report.
        """
        storage_provider = ReportService._create_storage_provider()
        strategy = CSVExportStrategy()
        
        current_date_str = timezone.localtime(
            timezone.now(), EmailService.get_business_timezone()
        ).strftime("%d-%m-%Y")
        if financial_year and financial_year.lower() != "all":
            file_key = f"Daily-Tracker-FY{financial_year}-{current_date_str}.csv"
        else:
            file_key = f"Daily-Tracker-{current_date_str}.csv"
        
        pending_statuses = [
            'Pending with Engg',
            'Pending with Costing',
            'Pending with Sales',
            'Sales to Quote',
        ]
        queryset = Enquiry.objects.filter(status__in=pending_statuses).order_by('-created_at')
        
        if financial_year and financial_year.lower() != "all":
            queryset = FinancialYearService.apply_fy_filter(queryset, financial_year)
        
        completed_path = strategy.export(
            queryset=queryset,
            storage_provider=storage_provider,
            file_key=file_key
        )
        return completed_path
