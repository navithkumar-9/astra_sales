from django.db import models
from .base import TimeStampedModel

class OfficialHoliday(TimeStampedModel):
    name = models.CharField(max_length=255)
    date = models.DateField(unique=True, db_index=True)

    class Meta:
        db_table = "official_holidays"
        verbose_name = "Official Holiday"
        verbose_name_plural = "Official Holidays"
        ordering = ["date"]

    def __str__(self):
        return f"{self.name} ({self.date})"
