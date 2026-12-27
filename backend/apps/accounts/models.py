import re

from django.core.exceptions import ValidationError
from django.db import models

DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]")
# Anyone can get an address here: allowing one of these would open registration to everybody.
PUBLIC_MAIL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "msn.com", "yahoo.com", "ymail.com",
               "icloud.com", "me.com", "aol.com", "gmx.com", "mail.com", "proton.me", "protonmail.com", "zoho.com", "yandex.com"}


class AllowedDomain(models.Model):
    """An organisation whose people may register on the public page with their work email."""

    domain = models.CharField("email domain", max_length=253, unique=True, help_text=(
        "The part of the email after @, for example isdb.org. The match is exact: mail.isdb.org would need a row of its own."))
    organisation = models.CharField(max_length=80, blank=True, help_text="For your own reference. It is not shown to visitors.")
    created = models.DateTimeField("added", auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "allowed email domain"

    def __str__(self):
        return self.domain

    def clean(self):
        self.organisation = self.organisation.strip()

    def clean_fields(self, exclude=None):
        # Before the unique check: "@ISDB.org" and "name@isdb.org" both mean isdb.org.
        self.domain = (self.domain or "").strip().lower().rpartition("@")[2]
        super().clean_fields(exclude)
        if not DOMAIN.fullmatch(self.domain):
            raise ValidationError({"domain": "Enter an email domain, for example isdb.org."})
        if self.domain in PUBLIC_MAIL:
            raise ValidationError({"domain": f"Anyone can get a {self.domain} address, so this would open registration to "
                                             "everybody. Add the person under Users instead."})
