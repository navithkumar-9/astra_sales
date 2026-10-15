from django.db import models
from .base import TimeStampedModel

class MailCC(TimeStampedModel):
    email = models.EmailField(unique=True, verbose_name="CC Mail Id")

    class Meta:
        db_table = "mail_cc"
        verbose_name = "Email CC"
        verbose_name_plural = "Email CCs"

    def __str__(self):
        return self.email
