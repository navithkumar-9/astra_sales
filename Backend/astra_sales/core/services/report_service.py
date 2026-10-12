from django.utils import timezone
from core.models.enquiry import Enquiry
from core.services.export.strategies.csv_strategy import CSVExportStrategy
from core.services.export.storage.local_storage import LocalStorageProvider

class ReportService:
    """
    Dedicated service for generating the latest RFQ performance reports.
    Follows Single Responsibility Principle (SRP) and Open/Closed Principle (OCP).
    """

    @staticmethod
    def generate_latest_rfq_report(financial_year: str = None) -> str:
        """
        Generates the latest RFQ pipeline report as a CSV file.
        Saves it using the LocalStorageProvider with a daily-tracker style name.
        Supports filtering by financial year.
        
        Returns:
            str: The absolute local file path of the generated report.
        """
        storage_provider = LocalStorageProvider()
        strategy = CSVExportStrategy()
        
        # Name pattern matching the reference visual style: Daily-Tracker-DD-MM-YYYY.csv
        current_date_str = timezone.now().strftime("%d-%m-%Y")
        if financial_year and financial_year.lower() != "all":
            file_key = f"Daily-Tracker-FY{financial_year}-{current_date_str}.csv"
        else:
            file_key = f"Daily-Tracker-{current_date_str}.csv"
        
        # Filter strictly for active RFQ pipeline pending statuses:
        # Pending with Engg, Pending with Costing, Pending with Sales, Sales to Quote
        pending_statuses = [
            'Pending with Engg',
            'Pending with Costing',
            'Pending with Sales',
            'Sales to Quote',
        ]
        queryset = Enquiry.objects.filter(status__in=pending_statuses).order_by('-created_at')
        
        if financial_year and financial_year.lower() != "all":
            from core.services.financial_year_service import FinancialYearService
            queryset = FinancialYearService.apply_fy_filter(queryset, financial_year)
        
        # Export using strategy and storage provider
        completed_path = strategy.export(
            queryset=queryset,
            storage_provider=storage_provider,
            file_key=file_key
        )
        return completed_path
