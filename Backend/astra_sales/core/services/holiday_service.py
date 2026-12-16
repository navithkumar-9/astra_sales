from datetime import date
from typing import Optional
from django.utils import timezone
from core.models.official_holiday import OfficialHoliday

class HolidayService:
    @classmethod
    def is_business_day(cls, check_date: Optional[date] = None) -> bool:
        if check_date is None:
            check_date = timezone.localdate()
        if check_date.weekday() == 6:
            return False
        if OfficialHoliday.objects.filter(date=check_date).exists():
            return False
        return True

    @classmethod
    def get_holiday_name(cls, check_date: Optional[date] = None) -> Optional[str]:
        if check_date is None:
            check_date = timezone.localdate()
        if check_date.weekday() == 6:
            return "Sunday"
        holiday = OfficialHoliday.objects.filter(date=check_date).first()
        return holiday.name if holiday else None
