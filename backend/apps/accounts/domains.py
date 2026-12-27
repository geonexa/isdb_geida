"""
The email domains that may register on the public page. Administrators edit them in /admin > Allowed email domains.

Only registration and its verification codes are limited. Administrators add people with any email in /admin, and
every active account can sign in and reset its password.
"""
from .models import AllowedDomain

# Says nothing about who does have access.
NOT_ALLOWED = ("Your email provider or organisation doesn't have access to this platform. To get access, please contact the "
               "GEIDA team.")


def may_register(email):
    """The domain must match exactly: neither sub.isdb.org nor isdb.org.example.com counts as isdb.org."""
    return AllowedDomain.objects.filter(domain=email.strip().lower().rpartition("@")[2]).exists()
