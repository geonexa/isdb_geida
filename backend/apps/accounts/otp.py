"""
Email verification codes, kept in the server-side session (no database table needed).
A code is 6 digits, stored hashed, valid for OTP_TTL seconds, with a limited
number of attempts and a cooldown between resends. The code itself is only ever in the
email: it is never stored, sent to the browser or shown on a page, in development too
(there, emails are printed in the runserver console).
"""
import hashlib
import hmac
import secrets
import time

from django.conf import settings
from django.contrib.admin.models import CHANGE, LogEntry

from . import emails, limits

SESSION_KEY = "geida_verify"
OTP_TTL = getattr(settings, "OTP_TTL_SECONDS", 600)
OTP_MAX_ATTEMPTS = getattr(settings, "OTP_MAX_ATTEMPTS", 5)
OTP_RESEND_COOLDOWN = getattr(settings, "OTP_RESEND_COOLDOWN", 60)


class TooSoon(Exception):
    """Too many codes were sent to this mailbox."""
    def __init__(self, wait):
        super().__init__(f"wait {wait} s")
        self.wait = wait


def _hash(salt, code):
    return hmac.new(settings.SECRET_KEY.encode(), f"{salt}:{code}".encode(), hashlib.sha256).hexdigest()


def is_unverified(user):
    """A registered account whose email was never verified. An inactive account that has signed in before, or
    that an administrator activated or deactivated, stays off: a code must not bring it back."""
    if user.is_active or user.last_login is not None:
        return False
    # The admin records "Activated.", "Deactivated." or, from the user's page, the field name "Active".
    return not LogEntry.objects.filter(content_type__app_label="auth", content_type__model="user", object_id=str(user.pk),
                                       action_flag=CHANGE, change_message__icontains="activ").exists()


def pending(request):
    return request.session.get(SESSION_KEY)


def allow_email(email):
    """Raise TooSoon if this mailbox has had too many codes (counted across sessions)."""
    wait = limits.hit("email-gap", "code", email) or limits.hit("email", "code", email)
    if wait:
        raise TooSoon(wait)


def start(request, user, allowed=False):
    """Create a code for this user, email it, and remember it in the session. Raises TooSoon, or the mail
    server's error. `allowed`: allow_email was already called."""
    if not allowed:
        allow_email(user.email)
    code = f"{secrets.randbelow(1_000_000):06d}"
    salt = secrets.token_hex(16)
    data = {
        "user_id": user.pk,
        "email": user.email,
        "salt": salt,
        "hash": _hash(salt, code),
        # Ties the code to the password it was asked with: if someone registers the same address again
        # in between, this code stops working.
        "auth": user.get_session_auth_hash(),
        "expires": time.time() + OTP_TTL,
        "attempts": 0,
        "sent_at": time.time(),
    }
    request.session[SESSION_KEY] = data

    context = {"user": user, "code": code, "minutes": OTP_TTL // 60}
    emails.send("verification_code", "Your GEIDA verification code", context, user.email)
    return data


def seconds_until_resend(request):
    data = pending(request)
    if not data:
        return 0
    return max(0, int(OTP_RESEND_COOLDOWN - (time.time() - data["sent_at"])))


def check(request, code):
    """Return (ok, error_message)."""
    data = pending(request)
    if not data or "salt" not in data:
        return False, "Your verification session has ended. Sign in again to get a new code."
    if time.time() > data["expires"]:
        return False, "This code has expired. Send a new code and try again."
    # Counted in the shared cache as well: requests sent at the same moment each see the old session.
    attempts = max(data["attempts"] + 1, limits.count(f"code:{data['salt']}", OTP_TTL))
    if attempts > OTP_MAX_ATTEMPTS:
        return False, "Too many incorrect attempts. Send a new code and try again."
    data["attempts"] = attempts
    request.session[SESSION_KEY] = data
    if not hmac.compare_digest(_hash(data["salt"], code), data["hash"]):
        left = OTP_MAX_ATTEMPTS - attempts
        return False, f"That code isn't right. {left} attempt{'s' if left != 1 else ''} left."
    return True, ""


def clear(request):
    request.session.pop(SESSION_KEY, None)
