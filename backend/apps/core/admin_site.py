"""
GEIDA administration: Django's admin with GEIDA's look (templates/admin, static/admin/geida), its tables
grouped by subject in the side menu, and an overview page. New tables appear by themselves: register them in
their app's admin.py and add them to MENU (otherwise they are listed under "Other").
"""
from datetime import timedelta
from pathlib import Path

from django.apps import apps
from django.contrib.admin import AdminSite
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

# (heading, [(model, name shown in the menu)])
MENU = [
    ("Users and access", [
        ("auth.User", "Users"),
        ("accounts.AllowedDomain", "Allowed email domains"),
        ("auth.Group", "Groups"),
        ("admin.LogEntry", "Admin activity"),
    ]),
    ("Projects", [
        ("projects.Project", "Projects"),
        ("projects.ProjectArea", "Project areas"),
        ("projects.Indicator", "Indicators"),
        ("projects.ProjectDocument", "Documents"),
        ("projects.ProjectLog", "Project history"),
    ]),
    ("Analyses", [
        ("analysis.Module", "Available analyses"),
        ("analysis.ModuleRun", "Analysis runs"),
        ("analysis.Evidence", "Evidence"),
        ("toolbox.ToolRun", "Toolbox runs"),
        ("toolbox.ToolUpload", "Toolbox files"),
    ]),
    ("Reports and maps", [
        ("reports.Report", "Reports"),
        ("reports.ReportVersion", "Report versions"),
        ("projects.MapLayout", "Map layouts"),
        ("projects.MapTemplate", "Map templates"),
        ("projects.MapSettings", "Map settings"),
        ("geoportal.ProjectArea", "Saved map areas"),
    ]),
    ("Reference data", [
        ("projects.CRI", "Core Result Indicators"),
        ("boundaries.AdminUnit", "Administrative units"),
        ("reference.ReferenceDataset", "Dataset loads"),
    ]),
]


MENU_NAMES = {label: name for _, rows in MENU for label, name in rows}
LOOK = [Path(__file__).parent / "static/admin/geida" / name for name in ("admin.css", "admin.js")]


def menu_name(model):
    return MENU_NAMES.get(model._meta.label) or str(model._meta.verbose_name_plural).capitalize()


class GeidaAdminSite(AdminSite):
    site_header = "GEIDA administration"
    site_title = "GEIDA administration"
    index_title = "Overview"
    site_url = "/"
    index_template = "admin/index.html"

    def each_context(self, request):
        match = request.resolver_match
        names = {f"{m._meta.app_label}_{m._meta.model_name}": menu_name(m) for m in self._registry}
        table = (match.url_name or "").rpartition("_")[0] if match else ""      # projects_project_change
        return super().each_context(request) | {
            "menu_name": names.get(table),
            # Added to the stylesheet's address, so browsers fetch it again when it changes.
            "look_version": int(max(f.stat().st_mtime for f in LOOK)),
        }

    def get_app_list(self, request, app_label=None):
        found = super().get_app_list(request, app_label)
        if app_label:
            return found
        models = {m["model"]._meta.label: m for app in found for m in app["models"]}
        groups = []
        for heading, entries in MENU:
            rows = [models.pop(label) | {"name": name} for label, name in entries if label in models]
            groups.append((heading, rows))
        groups.append(("Other", list(models.values())))
        return [{"name": heading, "app_label": "geida-" + heading.lower().replace(" ", "-"), "app_url": "",
                 "has_module_perms": True, "models": rows} for heading, rows in groups if rows]

    def index(self, request, extra_context=None):
        return super().index(request, {**self._overview(request), **(extra_context or {})})

    def _overview(self, request):
        """Counts and short lists for the overview page: only of what this person may see."""
        def rows(label, **filters):
            model = apps.get_model(label)
            if not self.is_registered(model) or not self._registry[model].has_view_permission(request):
                return None
            return model._default_manager.filter(**filters)

        def url(label, query=""):
            app, model = label.lower().split(".")
            return reverse(f"admin:{app}_{model}_changelist", current_app=self.name) + query

        cards, week = [], timezone.now() - timedelta(days=7)

        def card(title, number, link, note="", alert=False):
            cards.append({"title": title, "number": number, "url": link, "note": note, "alert": alert})

        users, projects = rows("auth.User"), rows("projects.Project")
        runs, tools = rows("analysis.ModuleRun"), rows("toolbox.ToolRun")
        reports = rows("reports.Report")
        out = {"cards": cards}
        if projects is not None:
            waiting = projects.filter(status="review")
            card("Waiting for review", waiting.count(), url("projects.Project", "?status__exact=review"),
                 "projects submitted", alert=True)
            card("Projects", projects.count(), url("projects.Project"),
                 f"{projects.filter(status='published').count()} published")
            out["waiting"] = waiting.select_related("owner").order_by("submitted_at")[:6]
        if users is not None:
            unverified = users.filter(is_active=False, last_login=None).count()
            card("Users", users.count(), url("auth.User"),
                 f"{unverified} not signed in yet" if unverified else f"{users.filter(date_joined__gte=week).count()} new this week")
            out["new_users"] = users.order_by("-date_joined")[:6]
        if runs is not None:
            busy = Q(status__in=["queued", "running"])
            card("Analysis runs", runs.count(), url("analysis.ModuleRun"), f"{runs.filter(busy).count()} in progress")
            failed = runs.filter(status="failed", created__gte=week)
            card("Failed this week", failed.count(), url("analysis.ModuleRun", "?status__exact=failed"),
                 "analysis runs", alert=True)
            out["failed"] = failed.select_related("project", "module").order_by("-created")[:6]
        if tools is not None:
            card("Toolbox runs", tools.count(), url("toolbox.ToolRun"), f"{tools.filter(status='failed').count()} failed")
        if reports is not None:
            card("Reports", reports.count(), url("reports.Report"), f"{reports.filter(updated__gte=week).count()} updated this week")
        return out
