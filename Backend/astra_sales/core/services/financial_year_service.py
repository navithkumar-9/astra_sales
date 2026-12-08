from datetime import date
from django.utils import timezone
from django.db.models import Min, Max
from core.models.enquiry import Enquiry
from core.services.cache_service import CacheService

class FinancialYearService:

    @classmethod
    def get_current_fy_code(cls, as_of_date=None) -> str:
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
    def normalize_fy_code(
        cls,
        fy_code=None,
        all_years: bool = False,
        default_to_current: bool = False,
    ) -> str:
        """Normalize incoming financial year parameters across list, count, and dashboard APIs."""
        if all_years:
            return "all"
        raw = str(fy_code).strip() if fy_code is not None else ""
        if not raw:
            return cls.get_current_fy_code() if default_to_current else "all"
        lower = raw.lower()
        if lower == "all":
            return "all"
        if lower == "current":
            return cls.get_current_fy_code()
        return raw

    @classmethod
    def get_fy_date_range(cls, fy_code: str):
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
                if end_year != start_year + 1:
                    raise ValueError(f"Invalid FY span: {fy_code}")
            else:
                end_year = start_year + 1

            start_date = date(start_year, 4, 1)
            end_date = date(end_year, 3, 31)
            return start_date, end_date
        except (ValueError, IndexError):
            return cls.get_fy_date_range(cls.get_current_fy_code())

    @classmethod
    def get_available_financial_years(cls):
        cached = CacheService.get_available_financial_years()
        if cached is not None:
            return cached

        current_fy = cls.get_current_fy_code()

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

        CacheService.set_available_financial_years(fy_list)
        return fy_list

    @classmethod
    def apply_fy_filter(cls, queryset, fy_code: str, date_field: str = "rfq_date"):
        if not fy_code or fy_code.lower() == "all":
            return queryset

        start_date, end_date = cls.get_fy_date_range(fy_code)
        if start_date and end_date:
            return queryset.filter(**{
                f"{date_field}__gte": start_date,
                f"{date_field}__lte": end_date,
            })

        return queryset
