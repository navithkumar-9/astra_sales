"""
Financial Year Service (SOLID - Single Responsibility Principle).
Handles Indian Financial Year (April 1 to March 31) calculations,
boundary lookups, and queryset filtering for Astra Sales.
"""

from datetime import date
from django.utils import timezone
from django.db.models import Min, Max


class FinancialYearService:
    """
    Service responsible for all Financial Year business logic.
    Follows Indian FY conventions: April 1 to March 31.
    """

    @classmethod
    def get_current_fy_code(cls, as_of_date=None) -> str:
        """
        Return the FY code string for a given date or current system date.
        Example: 2026-09-29 -> '2026-27'
                 2026-02-15 -> '2025-26'
        """
        if as_of_date is None:
            as_of_date = timezone.now().date()

        year = as_of_date.year
        if as_of_date.month >= 4:
            start_year = year
            end_year = year + 1
        else:
            start_year = year - 1
            end_year = year

        return f"{start_year}-{str(end_year)[2:]}"

    @classmethod
    def get_fy_date_range(cls, fy_code: str):
        """
        Given a FY code (e.g., '2026-27' or '2026-2027'),
        return (start_date, end_date) as datetime.date objects.
        """
        if not fy_code or fy_code.lower() == "all":
            return None, None

        parts = fy_code.strip().split("-")
        try:
            start_year = int(parts[0])
            if start_year < 100:
                start_year += 2000

            if len(parts) > 1:
                end_str = parts[1]
                if len(end_str) == 2:
                    end_year = (start_year // 100) * 100 + int(end_str)
                else:
                    end_year = int(end_str)
                    if end_year < 100:
                        end_year += 2000
            else:
                end_year = start_year + 1

            start_date = date(start_year, 4, 1)
            end_date = date(end_year, 3, 31)
            return start_date, end_date
        except (ValueError, IndexError):
            # Fallback to current FY if invalid format
            return cls.get_fy_date_range(cls.get_current_fy_code())

    @classmethod
    def get_available_financial_years(cls):
        """
        Inspect available enquiry dates in database and return structured FY options.
        """
        from core.models.enquiry import Enquiry

        current_fy = cls.get_current_fy_code()

        # Query date bounds from existing enquiries
        date_bounds = Enquiry.objects.aggregate(
            min_date=Min("rfq_date"),
            max_date=Max("rfq_date")
        )
        min_date = date_bounds.get("min_date") or date(2024, 4, 1)
        max_date = date_bounds.get("max_date") or timezone.now().date()

        min_start_year = min_date.year if min_date.month >= 4 else min_date.year - 1
        max_end_year = max_date.year + 1 if max_date.month >= 4 else max_date.year

        fy_list = []
        for start_year in range(max_end_year - 1, min_start_year - 1, -1):
            code = f"{start_year}-{str(start_year + 1)[2:]}"
            is_curr = (code == current_fy)
            label = f"FY {code}" + (" (Current)" if is_curr else "")
            fy_list.append({
                "code": code,
                "label": label,
                "is_current": is_curr,
                "start_date": f"{start_year}-04-01",
                "end_date": f"{start_year + 1}-03-31",
            })

        # Ensure current FY is in list if not already
        if not any(f["code"] == current_fy for f in fy_list):
            parts = current_fy.split("-")
            sy = int(parts[0])
            fy_list.insert(0, {
                "code": current_fy,
                "label": f"FY {current_fy} (Current)",
                "is_current": True,
                "start_date": f"{sy}-04-01",
                "end_date": f"{sy + 1}-03-31",
            })

        return fy_list

    @classmethod
    def apply_fy_filter(cls, queryset, fy_code: str, date_field: str = "rfq_date"):
        """
        Filter queryset by financial year.
        If fy_code == 'all', returns queryset unmodified.
        """
        if not fy_code or fy_code.lower() == "all":
            return queryset

        start_date, end_date = cls.get_fy_date_range(fy_code)
        if start_date and end_date:
            return queryset.filter(**{
                f"{date_field}__gte": start_date,
                f"{date_field}__lte": end_date,
            })

        return queryset
