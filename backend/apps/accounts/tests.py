"""Accounts: emails, registration and codes, sign-in limits, and what must never reach the browser."""
import json
import re
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import caches
from django.test import Client, TestCase, override_settings

from . import limits
from .models import AllowedDomain

PW = "Str0ng-pass-2026"
LOCMEM = {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}


@override_settings(CACHES={"default": LOCMEM, "limits": {**LOCMEM, "LOCATION": "limits"}})
class AccountsTestCase(TestCase):
    domains = ["example.org"]       # that may register

    def setUp(self):
        caches["limits"].clear()
        self.allow(*self.domains)

    def allow(self, *domains):
        AllowedDomain.objects.all().delete()
        AllowedDomain.objects.bulk_create(AllowedDomain(domain=d, organisation=d) for d in domains)

    def post(self, url, body=None, client=None, **headers):
        return (client or self.client).post(url, json.dumps(body or {}), content_type="application/json", **headers)

    def register(self, email="amina@example.org", password=PW, client=None, **extra):
        return self.post("/api/auth/register/", {"first_name": "Amina", "last_name": "Noor", "email": email,
                                                 "password1": password, "password2": password, "accept": True, **extra}, client)

    def sign_in(self, password=PW, email="amina@example.org", client=None, **headers):
        return self.post("/api/auth/sign-in/", {"username": email, "password": password}, client, **headers)

    def code(self, index=-1):
        return re.search(r"^\s+(\d{6})$", mail.outbox[index].body, re.M).group(1)

    def next_minute(self):
        """Past the wait between two codes."""
        caches["limits"].clear()


class EmailTests(AccountsTestCase):

    def parts(self, message):
        """(text, html, image part) of the message as it is sent."""
        found = {p.get_content_type(): p for p in message.message().walk()}
        return found["text/plain"].get_content(), found["text/html"].get_content(), found["image/png"]

    def check_logos(self, message, html, image):
        self.assertIn('src="cid:geida-logos"', html)
        self.assertEqual((image["Content-ID"], image.get_content_disposition()), ("<geida-logos>", "inline"))
        self.assertLess(len(message.message().as_bytes()), 40_000)       # stays light to send and open

    def test_register_and_verify(self):
        pw = "Str0ng-pass-2026"
        r = self.post("/api/auth/register/", {"first_name": "Amina", "last_name": "O'Neil", "email": "amina@example.org",
                                              "password1": pw, "password2": pw, "accept": True})
        self.assertEqual(r.status_code, 201, r.content)
        self.assertFalse(r.json()["email_failed"])
        self.assertEqual(mail.outbox[0].to, ["amina@example.org"])
        text, html, image = self.parts(mail.outbox[0])
        self.check_logos(mail.outbox[0], html, image)
        code = re.search(r"^\s+(\d{6})$", text, re.M).group(1)
        self.assertIn(code, html)
        self.assertIn("Dear Amina", html)
        self.assertEqual(self.post("/api/auth/verify/", {"code": code}).status_code, 200)

    def test_password_reset(self):
        user = get_user_model().objects.create_user("amina", "amina@example.org", "Str0ng-pass-2026", first_name="Amina")
        self.assertEqual(self.post("/api/auth/password-reset/", {"email": user.email}).status_code, 200)
        self.assertEqual(mail.outbox[0].subject, "Reset your GEIDA password")
        text, html, image = self.parts(mail.outbox[0])
        self.check_logos(mail.outbox[0], html, image)
        link = re.search(r"http\S+/accounts/password-reset/(\S+)/(\S+)", text)
        self.assertEqual(html.count(f'href="{link.group(0)}"'), 2)
        r = self.client.get(f"/api/auth/password-reset/{link.group(1)}/{link.group(2)}/")
        self.assertTrue(r.json()["valid"])

    def test_password_reset_does_not_reveal_accounts(self):
        get_user_model().objects.create_user("amina", "amina@example.org", "Str0ng-pass-2026")
        with mock.patch("apps.accounts.emails.send", side_effect=OSError("mail server down")), \
                self.assertLogs("apps.accounts.forms", "ERROR"):
            known = self.post("/api/auth/password-reset/", {"email": "amina@example.org"})
        unknown = self.post("/api/auth/password-reset/", {"email": "nobody@example.org"})
        self.assertEqual((known.status_code, known.json()), (unknown.status_code, unknown.json()))
        self.assertEqual(mail.outbox, [])


class RegisterTests(AccountsTestCase):
    @override_settings(DEBUG=True)
    def test_code_never_reaches_the_browser(self):
        r = self.register()
        code = self.code()
        self.assertNotIn("dev_code", r.json()["verify"])
        for body in (r.content, self.client.get("/api/auth/verify/").content, json.dumps(dict(self.client.session)).encode()):
            self.assertNotIn(code.encode(), body)

    def test_code_attempts_and_single_use(self):
        self.register()
        code = self.code()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            self.assertEqual(self.post("/api/auth/verify/", {"code": wrong}).status_code, 400)
        self.assertIn("Too many", self.post("/api/auth/verify/", {"code": code}).json()["error"])
        self.assertFalse(get_user_model().objects.get().is_active)
        self.next_minute()
        self.assertEqual(self.sign_in().status_code, 403)       # still in this browser's wait: no second email
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self.sign_in(client=(other := Client())).status_code, 403)
        self.assertEqual(self.post("/api/auth/verify/", {"code": self.code()}, other).status_code, 200)
        self.assertEqual(self.post("/api/auth/verify/", {"code": self.code()}, other).status_code, 404)

    def test_attempts_counted_across_simultaneous_requests(self):
        self.register()
        salt = self.client.session["geida_verify"]["salt"]
        for _ in range(5):                                      # as if five other requests read the same session
            limits.count(f"code:{salt}", 600)
        self.assertIn("Too many", self.post("/api/auth/verify/", {"code": self.code()}).json()["error"])

    def test_deactivated_account_stays_deactivated(self):
        self.register()
        self.post("/api/auth/verify/", {"code": self.code()})
        get_user_model().objects.update(is_active=False)        # by an administrator
        self.next_minute()
        r = self.sign_in(client=Client())
        self.assertEqual(r.status_code, 403)
        self.assertNotIn("verify", r.json())
        self.assertEqual(len(mail.outbox), 1)

    def test_registering_again_replaces_an_unverified_account(self):
        stranger = Client()
        self.register(password="Someone-else-1", client=stranger)
        self.next_minute()
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(get_user_model().objects.count(), 1)
        # The first registration's code no longer works, the new one does, with the new password.
        self.assertEqual(self.post("/api/auth/verify/", {"code": self.code(0)}, stranger).status_code, 404)
        self.assertFalse(get_user_model().objects.get().is_active)
        self.assertEqual(self.post("/api/auth/verify/", {"code": self.code()}).status_code, 200)
        self.assertEqual(self.sign_in(client=Client()).status_code, 200)
        self.assertEqual(self.sign_in("Someone-else-1", client=Client()).status_code, 400)
        # A verified account can't be registered again.
        self.next_minute()
        r = self.register(client=Client(), password="x")
        self.assertEqual((r.status_code, r.json()["registered"]), (409, True))

    def test_email_limits(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.register(client=Client()).status_code, 429)      # a new session doesn't avoid the wait
        self.assertEqual(self.sign_in(client=Client()).status_code, 429)
        self.assertEqual(len(mail.outbox), 1)
        get_user_model().objects.create_user("omar", "omar@example.org", PW)
        for _ in range(3):
            self.assertEqual(self.post("/api/auth/password-reset/", {"email": "omar@example.org"}).status_code, 200)
        self.assertEqual(len(mail.outbox), 2)

    def test_names_can_not_carry_links(self):
        for name in ("Win at http://evil.example", "www.evil.example", "evil.com", "<b>Hi</b>"):
            self.assertIn("first_name", self.register(first_name=name).json()["errors"], name)
        self.assertEqual(self.register(first_name="Jean-Luc St. O'Neil", last_name="محمد").status_code, 201)


class DomainTests(AccountsTestCase):
    domains = ["isdb.org", "expocitydubai.ae"]

    def test_only_the_two_domains_can_register(self):
        for email in ("amina@isdb.org", "Omar@ExpoCityDubai.AE"):
            self.assertEqual(self.register(email).status_code, 201, email)
        for email in ("a@gmail.com", "a@isdb.org.evil.com", "a@evilisdb.org", "a@mail.isdb.org", "a@expocitydubai.com",
                      '"a@isdb.org"@evil.com'):
            r = self.register(email)
            self.assertEqual(r.status_code, 400, email)
            message = r.json()["errors"]["email"][0]
            self.assertIn("doesn't have access to this platform", message)
            self.assertNotRegex(message.lower(), "isdb|expo")          # not who does have access
        self.assertEqual((get_user_model().objects.count(), len(mail.outbox)), (2, 2))

    def test_active_accounts_of_other_domains_keep_working(self):
        get_user_model().objects.create_user("guest@example.org", "guest@example.org", PW)
        self.assertEqual(self.sign_in(email="guest@example.org").status_code, 200)
        self.assertEqual(self.register("guest@example.org", client=Client()).status_code, 409)     # told to sign in
        self.post("/api/auth/password-reset/", {"email": "guest@example.org"})
        self.assertEqual(len(mail.outbox), 1)

    def test_old_unverified_accounts_can_not_be_verified(self):
        self.allow("example.org")
        self.register()
        self.allow(*self.domains)
        self.next_minute()
        self.assertEqual(self.post("/api/auth/verify/", {"code": self.code()}).status_code, 403)
        r = self.sign_in(client=Client())
        self.assertEqual(r.status_code, 403)
        self.assertNotIn("verify", r.json())
        self.assertEqual(self.register().status_code, 400)
        self.assertEqual(len(mail.outbox), 1)
        self.assertFalse(get_user_model().objects.get().is_active)


class DomainAdminTests(AccountsTestCase):
    def allow(self, *domains):
        """Keep the list a new installation starts with."""

    def save(self, domain, organisation="Partner"):
        return self.admin.post("/admin/accounts/alloweddomain/add/", {"domain": domain, "organisation": organisation}, follow=True)

    def test_administrator_edits_the_list(self):
        listed = lambda: list(AllowedDomain.objects.values_list("domain", flat=True))
        self.assertEqual(listed(), ["isdb.org", "expocitydubai.ae"])
        self.assertEqual(self.register("a@partner.org").status_code, 400)
        self.admin = Client()
        self.admin.force_login(get_user_model().objects.create_superuser("boss", "boss@isdb.org", PW))
        self.save(" @Partner.ORG ")
        self.assertEqual(listed(), ["isdb.org", "expocitydubai.ae", "partner.org"])
        self.assertEqual(self.register("a@partner.org").status_code, 201)
        for bad, message in (("name@partner.org", "already exists"), ("partner", "Enter an email domain"), ("a b.org", "Enter an email domain"),
                             ("http://x.org/", "Enter an email domain"), ("Gmail.com", "open registration to everybody")):
            self.assertContains(self.save(bad), message)
        self.assertEqual(len(listed()), 3)
        AllowedDomain.objects.all().delete()
        self.assertEqual(self.register("b@isdb.org").status_code, 400)

    def test_only_administrators_or_permitted_staff(self):
        staff = get_user_model().objects.create_user("staff", "staff@isdb.org", PW, is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get("/admin/accounts/alloweddomain/").status_code, 403)
        self.assertEqual(self.client.post("/admin/accounts/alloweddomain/add/", {"domain": "x.org", "organisation": "X"}).status_code, 403)


class InvitationTests(AccountsTestCase):
    domains = ["isdb.org"]

    def setUp(self):
        super().setUp()
        self.admin = Client()
        self.admin.force_login(get_user_model().objects.create_superuser("boss", "boss@isdb.org", PW))

    def add(self):
        # Tests never commit: run the hook at once, inside the request as on the server.
        with mock.patch("apps.accounts.admin.transaction.on_commit", side_effect=lambda f: f()):
            return self.admin.post("/admin/auth/user/add/", {"email": "Guest@Example.org", "first_name": "Lina", "last_name": "Ali"},
                                   follow=True)

    def test_added_person_chooses_a_password_and_signs_in(self):
        self.assertContains(self.admin.get("/admin/auth/user/add/"), "You can add any email here")
        self.assertContains(self.add(), "Invitation sent to guest@example.org")
        message = mail.outbox[0]
        self.assertEqual((message.to, message.subject), (["guest@example.org"], "Your GEIDA account"))
        path = re.search(r"/accounts/password-reset/(\S+)", message.body).group(1)
        self.assertIn(path, message.alternatives[0][0])
        new = {"new_password1": PW, "new_password2": PW}
        self.assertEqual(self.post(f"/api/auth/password-reset/{path}/", new).status_code, 200)
        self.assertEqual(self.post(f"/api/auth/password-reset/{path}/", new).status_code, 400)      # works once
        self.assertEqual(self.sign_in(email="guest@example.org").status_code, 200)

    def test_expired_invitation_can_be_replaced(self):
        self.add()
        self.post("/api/auth/password-reset/", {"email": "guest@example.org"})
        self.assertEqual(mail.outbox[-1].subject, "Reset your GEIDA password")

    def test_failed_email_keeps_the_account(self):
        with mock.patch("apps.accounts.emails.send", side_effect=OSError("down")), self.assertLogs("apps.accounts.admin", "ERROR"):
            self.assertContains(self.add(), "invitation email could not be sent")
        self.assertTrue(get_user_model().objects.get(email="guest@example.org").is_active)


class SignInTests(AccountsTestCase):
    def setUp(self):
        super().setUp()
        self.user = get_user_model().objects.create_user("amina@example.org", "amina@example.org", PW)

    def test_password_guessing_is_limited(self):
        for _ in range(10):
            self.assertEqual(self.sign_in("wrong").status_code, 400)
        r = self.sign_in()                                      # even the right password waits now
        self.assertEqual(r.status_code, 429)
        self.assertGreater(int(r["Retry-After"]), 0)
        # Behind the proxy, another visitor is not affected; made-up earlier addresses don't help.
        self.assertEqual(self.sign_in("wrong", HTTP_X_FORWARDED_FOR="9.9.9.9, 127.0.0.1").status_code, 429)
        self.assertEqual(self.sign_in(HTTP_X_FORWARDED_FOR="203.0.113.7").status_code, 200)

    def test_success_clears_the_count(self):
        for _ in range(3):
            for _ in range(5):
                self.sign_in("wrong", client=Client())
            self.assertEqual(self.sign_in(client=Client()).status_code, 200)

    def test_admin_sign_in_is_limited(self):
        for _ in range(10):
            self.client.post("/admin/login/", {"username": "amina@example.org", "password": "wrong"})
        r = self.client.post("/admin/login/", {"username": "amina@example.org", "password": PW})
        self.assertEqual(r.status_code, 429)
        self.assertEqual(self.client.get("/admin/login/").status_code, 200)

    def test_works_without_the_limits_cache(self):
        down = {**LOCMEM, "BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": "redis://127.0.0.1:1/0"}
        with override_settings(CACHES={"default": LOCMEM, "limits": down}), self.assertLogs("apps.accounts.limits", "ERROR"):
            self.assertEqual(self.sign_in().status_code, 200)

    def test_same_answer_for_unknown_accounts(self):
        a, b = self.sign_in("wrong"), self.sign_in("wrong", email="nobody@example.org")
        self.assertEqual((a.status_code, a.json()), (b.status_code, b.json()))
        self.assertEqual(self.sign_in(email="a\x00b").status_code, 400)

    def test_session_and_csrf(self):
        self.client.cookies["sessionid"] = old = "attacker-chosen"
        self.sign_in()
        self.assertNotEqual(self.client.cookies["sessionid"].value, old)       # new session id on sign-in
        self.assertTrue(self.client.cookies["sessionid"]["httponly"])
        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(self.sign_in(client=strict).status_code, 403)

    def test_reset_link_signs_out_and_works_once(self):
        elsewhere = Client()
        self.sign_in(client=elsewhere)
        self.post("/api/auth/password-reset/", {"email": self.user.email})
        path = re.search(r"/accounts/password-reset/(\S+)", mail.outbox[0].body).group(1)
        new = {"new_password1": "Another-pass-77", "new_password2": "Another-pass-77"}
        self.assertEqual(self.post(f"/api/auth/password-reset/{path}/", new).status_code, 200)
        self.assertEqual(self.post(f"/api/auth/password-reset/{path}/", new).status_code, 400)
        self.assertIsNone(elsewhere.get("/api/auth/me/").json()["user"])
