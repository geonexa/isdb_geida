"""
GEIDA emails: a plain-text and an HTML version from the same template name
(templates/accounts/email/<name>.txt and .html, on base.html).

The logos (IsDB and GEIDA in one 17 KB PNG, twice its display size for sharp screens) travel inside the
message, so they show without loading anything from a server.
"""
from email.message import MIMEPart
from functools import lru_cache
from pathlib import Path

from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone

LOGOS = Path(__file__).resolve().parent / "email_assets" / "logos.png"
LOGOS_CID = "geida-logos"


@lru_cache(maxsize=1)
def _logos():
    return LOGOS.read_bytes()


def send(name, subject, context, to):
    """Send templates/accounts/email/<name> to one address. Raises if the mail server refuses it."""
    context = {**context, "subject": subject, "logos": f"cid:{LOGOS_CID}", "year": timezone.now().year}
    message = EmailMultiAlternatives(subject, render_to_string(f"accounts/email/{name}.txt", context), to=[to])
    message.attach_alternative(render_to_string(f"accounts/email/{name}.html", context), "text/html")
    image = MIMEPart()
    image.set_content(_logos(), maintype="image", subtype="png", disposition="inline",
                      filename="geida-logos.png", cid=f"<{LOGOS_CID}>")
    message.attach(image)
    message.send()
