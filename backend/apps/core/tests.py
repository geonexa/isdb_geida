"""The administration: every table's pages open, roles and accounts are protected, and actions do what they say."""
import tempfile
from pathlib import Path

from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts import otp
from apps.accounts.admin import role_of
from apps.analysis.models import Evidence, Module, ModuleRun
from apps.boundaries.models import AdminUnit
from apps.core.admin_site import MENU
from apps.geoportal.models import ProjectArea as SavedArea
from apps.projects.models import CRI, Indicator, MapLayout, MapSettings, MapTemplate, Project, ProjectArea, ProjectDocument, ProjectLog
from apps.reference.models import ReferenceDataset
from apps.reports.models import Report, ReportVersion
from apps.toolbox.models import ToolRun, ToolUpload

User = get_user_model()
PW = "Str0ng-pass-2026"


def sample_data(owner):
    """One row in every table of the administration."""
    box = MultiPolygon(Polygon.from_bbox((34, 2, 35, 3)))
    p = Project.objects.create(code="DEMO-01", title="Water supply for rural districts", country_iso3="UGA",
                               country_name="Uganda", sector="water", stage="PCN", status="review", owner=owner)
    ProjectArea.objects.create(project=p, method="draw", geom=box, area_km2=12300)
    cri = CRI.objects.create(code="1.1", group_no=1, group_name="Water", name="People with safe water", unit="number")
    ind = Indicator.objects.create(project=p, statement="People with access to safe water", cri=cri, target_value=50000)
    ProjectDocument.objects.create(project=p, title="Concept note", url="https://example.org/pcn.pdf")
    ProjectLog.objects.create(project=p, user=owner, action="submitted")
    MapLayout.objects.create(user=owner, project=p, layout={})
    MapTemplate.objects.create(user=owner, name="A4 landscape", layout={})
    MapSettings.objects.create(user=owner)
    SavedArea.objects.create(owner=owner, name="North", geom=box)
    AdminUnit.objects.create(gid="UGA", level=0, iso3="UGA", country="Uganda", name="Uganda", geom=box)
    module = Module.objects.create(id="water.access", version="1.0.0", title="Water access", manifest={"id": "water.access"})
    run = ModuleRun.objects.create(project=p, module=module, module_version="1.0.0", phase="preparation", status="failed",
                                   created_by=owner, error="No data for this area", params={"year": 2024}, log="started")
    Evidence.objects.create(project=p, run=run, indicator=ind, phase="preparation", instrument="PPRR", label="Safe water", role="measure")
    ToolRun.objects.create(project=p, created_by=owner, tool="buffer", tool_title="Buffer", engine="geida", name="Buffer 5 km",
                           status="done", size_bytes=2_500_000)
    ToolUpload.objects.create(project=p, created_by=owner, name="roads.gpkg", kind="vector", file="roads.gpkg", size_bytes=900)
    report = Report.objects.create(project=p, title="Baseline report", author=owner, share_token="secret-share-token")
    ReportVersion.objects.create(report=report, number=1, status="done", pages=12, created_by=owner)
    ReferenceDataset.objects.create(catalog="reference", dataset="gadm", title="GADM boundaries", status="loaded", folder="/data")
    return p


class AdminTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser("boss@example.org", "boss@example.org", PW, first_name="Head", last_name="Admin")
        cls.amina = User.objects.create_user("amina@example.org", "amina@example.org", PW, first_name="Amina", last_name="Noor")
        cls.project = sample_data(cls.amina)
        cls.users = reverse("admin:auth_user_changelist")

    def setUp(self):
        self.client.force_login(self.boss)

    def page(self, user):
        return reverse("admin:auth_user_change", args=[user.pk])

    def act(self, action, *users):
        return self.client.post(self.users, {"action": action, "_selected_action": [u.pk for u in users]}, follow=True)

    def form(self, user, **changes):
        user.refresh_from_db()
        data = {"first_name": user.first_name, "last_name": user.last_name, "email": user.email, "username": user.username,
                "role": role_of(user)} | ({"is_active": "on"} if user.is_active else {})
        return {k: v for k, v in (data | changes).items() if v is not None}


class PagesTests(AdminTestCase):
    def test_every_table_opens(self):
        LogEntry.objects.log_actions(self.boss.pk, [self.project], 2, change_message="x")
        for model, model_admin in admin.site._registry.items():
            base = f"admin:{model._meta.app_label}_{model._meta.model_name}"
            with self.subTest(model._meta.label):
                self.assertEqual(self.client.get(reverse(f"{base}_changelist")).status_code, 200)
                if model_admin.search_fields:
                    self.assertEqual(self.client.get(reverse(f"{base}_changelist") + "?q=demo").status_code, 200)
                obj = model._default_manager.first()
                self.assertIsNotNone(obj)
                r = self.client.get(reverse(f"{base}_change", args=[admin.utils.quote(obj.pk)]))
                self.assertEqual(r.status_code, 200)
                self.assertNotContains(r, "secret-share-token")
                if model_admin.has_add_permission(r.wsgi_request):
                    self.assertEqual(self.client.get(reverse(f"{base}_add")).status_code, 200)

    def test_titles_and_styles(self):
        r = self.client.get("/admin/admin/logentry/")
        self.assertContains(r, "<h1>Admin activity</h1>")
        self.assertContains(r, "geida/admin.css?v=")
        for page in ("change", "history", "delete"):
            r = self.client.get(reverse(f"admin:auth_user_{page}", args=[self.amina.pk]))
            self.assertContains(r, f'<a href="{self.users}">Users</a>')
            self.assertNotContains(r, "Authentication and Authorization</a>")
        css = (Path(__file__).parent / "static/admin/geida/admin.css").read_text()
        self.assertIn(".object-tools:not(:has(li)) { display: none; }", css)     # no Add button: title stays clear of the search

    def test_empty_json_can_be_saved(self):
        evidence = Evidence.objects.get()
        url = reverse("admin:analysis_evidence_change", args=[evidence.pk])
        form = self.client.get(url).context["adminform"].form
        data = {k: v for k, v in form.initial.items() if v is not None} | {"method": "{}", "data": ""}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        evidence.refresh_from_db()
        self.assertEqual((evidence.method, evidence.data), ({}, []))
        self.assertContains(self.client.post(url, data | {"data": "{}"}), "Enter a list")

    def test_files_go_with_the_record(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=Path(tmp)):
            version = ReportVersion.objects.get()
            folders = [ModuleRun.objects.get().workdir, ToolRun.objects.get().workdir, ToolUpload.objects.get().folder,
                       version.folder, version.report.folder]
            other = Path(tmp) / "runs" / "999999"
            for folder in [*folders, other]:
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "result.txt").write_text("x")
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(reverse("admin:reports_reportversion_delete", args=[version.pk]), {"post": "yes"})
            self.assertEqual([f.exists() for f in folders], [True, True, True, False, True])
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(reverse("admin:projects_project_delete", args=[self.project.pk]), {"post": "yes"})
            self.assertFalse(Project.objects.exists())
            self.assertEqual([f.exists() for f in folders], [False] * 5)
            self.assertTrue(other.exists())

    def test_every_table_is_in_the_menu(self):
        self.assertEqual({m._meta.label for m in admin.site._registry}, {label for _, rows in MENU for label, _ in rows})

    def test_overview(self):
        r = self.client.get("/admin/")
        self.assertContains(r, "DEMO-01")
        self.assertContains(r, "Analyses that failed this week")
        self.assertEqual({c["title"]: c["number"] for c in r.context["cards"]}["Waiting for review"], 1)

    def test_who_can_open_it(self):
        for user in (None, self.amina):
            self.client.logout()
            if user:
                self.client.force_login(user)
            self.assertRedirects(self.client.get("/admin/"), "/admin/login/?next=/admin/")
        self.assertContains(self.client.get("/admin/login/"), "can't open the administration")
        staff = User.objects.create_user("staff@example.org", "staff@example.org", PW, is_staff=True)
        self.client.force_login(staff)
        r = self.client.get("/admin/")                    # no permissions: nothing listed, nothing counted
        self.assertEqual((r.context["cards"], r.context["app_list"]), ([], []))
        self.assertNotContains(r, "DEMO-01")
        self.assertEqual(self.client.get(self.users).status_code, 403)

    def test_status_change_is_checked_and_logged(self):
        bare = Project.objects.create(code="DEMO-02", title="No area", country_iso3="UGA", country_name="Uganda")
        for project, saved in ((bare, False), (self.project, True)):
            url = reverse("admin:projects_project_change", args=[project.pk])
            data = {k: v for k, v in self.client.get(url).context["adminform"].form.initial.items() if v is not None}
            data |= {"status": "published", "themes": "[]", "components": "[]"}
            for prefix in ("indicators", "documents"):
                data |= {f"{prefix}-TOTAL_FORMS": 0, f"{prefix}-INITIAL_FORMS": 0}
            r = self.client.post(url, data)
            project.refresh_from_db()
            self.assertEqual(project.status == "published", saved, r.context and r.context["errors"])
        self.assertIsNotNone(self.project.published_at)
        self.assertTrue(ProjectLog.objects.filter(project=self.project, action="published", user=self.boss).exists())


class UsersTests(AdminTestCase):
    def test_roles(self):
        for action, role in (("make_reviewer", "reviewer"), ("make_admin", "admin"), ("make_user", "user")):
            self.act(action, self.amina)
            self.amina = User.objects.get(pk=self.amina.pk)
            self.assertEqual(role_of(self.amina), role)
            for value in ("admin", "staff", "reviewer", "user"):
                found = self.client.get(f"{self.users}?role={value}").context["cl"].queryset
                self.assertEqual(self.amina in found, value == role, (value, role))
        for role in ("reviewer", "staff"):
            self.assertEqual(self.client.post(self.page(self.amina), self.form(self.amina, role=role)).status_code, 302)
            self.amina = User.objects.get(pk=self.amina.pk)
            self.assertEqual(role_of(self.amina), role)
            for value in ("admin", "staff", "reviewer", "user"):
                found = self.client.get(f"{self.users}?role={value}").context["cl"].queryset
                self.assertEqual(self.amina in found, value == role, (value, role))
        self.assertFalse(Group.objects.filter(name="GEIDA analysts").exists())
        self.assertGreaterEqual(LogEntry.objects.filter(object_id=str(self.amina.pk)).count(), 5)

    def test_own_account_is_protected(self):
        self.act("deactivate", self.boss)
        self.act("make_user", self.boss)
        self.client.post(self.page(self.boss), self.form(self.boss, role="user", is_active=None))
        self.boss.refresh_from_db()
        self.assertTrue(self.boss.is_active and self.boss.is_superuser)
        self.assertEqual(self.client.post(reverse("admin:auth_user_delete", args=[self.boss.pk]), {"post": "yes"}).status_code, 403)

    def test_limited_staff_cannot_raise_anyone(self):
        staff = User.objects.create_user("staff@example.org", "staff@example.org", PW, is_staff=True)
        staff.user_permissions.set(Permission.objects.filter(content_type__app_label="auth", content_type__model="user"))
        self.client.force_login(staff)
        self.act("make_admin", self.amina)
        for user in (staff, self.amina):
            self.client.post(self.page(user), self.form(user, role="admin", is_superuser="on", is_staff="on"))
        self.amina.refresh_from_db(); staff.refresh_from_db()
        self.assertFalse(self.amina.is_staff or self.amina.is_superuser or staff.is_superuser)
        # Nor touch an administrator: page, password, actions, deletion.
        self.assertEqual(self.client.post(self.page(self.boss), self.form(self.boss, email="x@example.org")).status_code, 403)
        password = reverse("admin:auth_user_password_change", args=[self.boss.pk])
        self.assertEqual(self.client.post(password, {"password1": "Another-pass-77", "password2": "Another-pass-77"}).status_code, 403)
        self.act("deactivate", self.boss)
        self.boss.refresh_from_db()
        self.assertTrue(self.boss.is_active and self.boss.check_password(PW))

    def test_deactivated_stays_off(self):
        new = User.objects.create_user("new@example.org", "new@example.org", PW, is_active=False)
        self.assertTrue(otp.is_unverified(new))
        self.act("activate", new)
        self.act("deactivate", new)
        new.refresh_from_db()
        self.assertFalse(new.is_active or otp.is_unverified(new))
        other = User.objects.create_user("other@example.org", "other@example.org", PW)
        self.client.post(self.page(other), self.form(other, is_active=None))       # from the user's page
        other.refresh_from_db()
        self.assertFalse(other.is_active or otp.is_unverified(other))

    def test_add_user(self):
        data = {"email": "Omar@Example.org", "first_name": "Omar", "last_name": "Ali", "usable_password": "true",
                "password1": PW, "password2": PW}
        self.assertEqual(self.client.post(reverse("admin:auth_user_add"), data).status_code, 302)
        omar = User.objects.get(email="omar@example.org")
        self.assertEqual((omar.username, omar.is_active, role_of(omar)), ("omar@example.org", True, "user"))
        self.assertContains(self.client.post(reverse("admin:auth_user_add"), data), "already exists")
        self.client.post(self.page(omar), self.form(omar, email="omar.ali@example.org"))
        omar.refresh_from_db()
        self.assertEqual(omar.username, "omar.ali@example.org")

    @override_settings(FRONTEND_URL="https://geida.example")
    def test_password_reset_action(self):
        off = User.objects.create_user("off@example.org", "off@example.org", PW, is_active=False)
        r = self.act("send_reset", self.amina, off)
        self.assertEqual([m.to for m in mail.outbox], [["amina@example.org"]])
        self.assertIn("https://geida.example/accounts/password-reset/", mail.outbox[0].body)
        self.assertContains(r, "1 user was skipped")

    def test_records_are_read_only(self):
        for name in ("admin_logentry", "projects_projectlog", "analysis_modulerun"):
            self.assertEqual(self.client.get(reverse(f"admin:{name}_add")).status_code, 403)
        entry = LogEntry.objects.log_actions(self.boss.pk, [self.project], 2, change_message="x")
        self.assertEqual(self.client.post(reverse("admin:admin_logentry_delete", args=[LogEntry.objects.first().pk]), {"post": "yes"}).status_code, 403)
        self.assertIsNotNone(entry)
        run = ModuleRun.objects.get()
        ModuleRun.objects.update(status="running")
        self.client.post(reverse("admin:analysis_modulerun_changelist"), {"action": "cancel_stuck", "_selected_action": [run.pk]})
        run.refresh_from_db()
        self.assertEqual(run.status, "cancelled")
