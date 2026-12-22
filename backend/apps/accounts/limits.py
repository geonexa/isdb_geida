"""
Limits on account requests: password guesses, new accounts, verification codes and emails.

Counters live in the "limits" cache (Redis, shared by every web worker). If it is unreachable the request
goes ahead and the problem is logged: signing in must not depend on Redis.
"""
import hashlib
import ipaddress
import logging
import time

from django.core.cache import caches
from django.http import HttpResponse

from apps.core.api import error

log = logging.getLogger(__name__)
MINUTE, HOUR = 60, 3600

# name: (requests allowed, per this many seconds)
LIMITS = {
    "sign-in": (10, 15 * MINUTE),            # one account from one address
    "sign-in-account": (50, HOUR),           # one account from anywhere
    "sign-in-ip": (100, 15 * MINUTE),        # one address (an office can share one)
    "register-ip": (30, HOUR),
    "reset-ip": (30, HOUR),
    "email": (5, HOUR),                      # emails to one mailbox, codes and reset links each
    "email-gap": (1, MINUTE),
}


def client_ip(request):
    """The visitor's address. Behind Apache (a local proxy) it is the last one in X-Forwarded-For; earlier
    ones can be made up by the visitor."""
    ip = request.META.get("REMOTE_ADDR", "")
    try:
        if ipaddress.ip_address(ip).is_loopback:
            last = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
            return str(ipaddress.ip_address(last)) if last else ip
    except ValueError:
        pass
    return ip


def _key(name, who, window):
    digest = hashlib.sha256("|".join(str(w).strip().lower() for w in who).encode()).hexdigest()[:32]
    return f"{name}:{digest}:{window}"


def count(key, seconds):
    """Add one to a counter and return it; 0 when the cache can't be reached."""
    try:
        cache = caches["limits"]
        cache.add(key, 0, seconds)
        return cache.incr(key)
    except ValueError:      # expired between the two calls
        return 1
    except Exception:  # noqa: BLE001
        log.exception("The limits cache is not reachable: request not counted")
        return 0


def hit(name, *who):
    """Count a request. Returns 0 if it is allowed, else the seconds to wait."""
    allowed, seconds = LIMITS[name]
    now = time.time()
    if count(_key(name, who, int(now // seconds)), seconds) <= allowed:
        return 0
    return int(seconds - now % seconds) + 1


def reset(name, *who):
    try:
        caches["limits"].delete(_key(name, who, int(time.time() // LIMITS[name][1])))
    except Exception:  # noqa: BLE001
        log.exception("The limits cache is not reachable")


def sign_in_wait(request, ident):
    ip = client_ip(request)
    return max(hit("sign-in-ip", ip), hit("sign-in-account", ident), hit("sign-in", ident, ip))


def signed_in(request, ident):
    reset("sign-in", ident, client_ip(request))


def wait_text(wait):
    if wait <= 90:
        return f"{wait} seconds"
    return f"{(wait + 59) // 60} minutes"


def too_many(wait, **extra):
    response = error(f"Too many attempts. Try again in {wait_text(wait)}.", 429, **extra)
    response["Retry-After"] = str(wait)
    return response


def limit_admin_sign_in(view):
    """The same password-guessing limits on the Django admin's own sign-in page."""
    def wrapped(request, *args, **kwargs):
        if request.method == "POST":
            ident = request.POST.get("username", "")
            wait = sign_in_wait(request, ident)
            if wait:
                return HttpResponse(f"Too many attempts. Try again in {wait_text(wait)}.", status=429,
                                    content_type="text/plain", headers={"Retry-After": str(wait)})
        response = view(request, *args, **kwargs)
        if request.method == "POST" and request.user.is_authenticated:
            signed_in(request, request.POST.get("username", ""))
        return response
    return wrapped
