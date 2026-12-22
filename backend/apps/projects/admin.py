from django import forms
from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from django.utils import timezone

from apps.core.admin_ui import JSONFormsMixin, ReadOnlyAdmin, json_view, status_pill

from .models import CRI, Indicator, MapLayout, MapSettings, MapTemplate, Project, ProjectArea, ProjectDocument, ProjectLog
from .views import missing_to_submit


class IndicatorInline(admin.TabularInline):
    model = Indicator
    extra = 0
    autocomplete_fields = ("cri",)
    fields = ("order", "level", "statement", "unit", "cri", "baseline_value", "baseline_year", "target_value", "target_year")


class DocumentInline(admin.TabularInline):
    model = ProjectDocument
    extra = 0


class ProjectForm(forms.ModelForm):
    def clean_status(self):
        status = self.cleaned_data["status"]
        if status != "draft" and "status" in self.changed_data:
            if not self.instance.pk:
                raise forms.ValidationError("Save the project as a draft first, then add its area.")
            missing = missing_to_submit(Project.objects.get(pk=self.instance.pk))
            if missing:
                raise forms.ValidationError("The project needs its identity fields and an area first.")
        return status


@admin.register(Project)
class ProjectAdmin(JSONFormsMixin, admin.ModelAdmin):
    form = ProjectForm
    list_display = ("code", "title", "country_name", "sector", "stage", status_pill(), "visible_to", "owner", "updated")
    list_filter = ("status", "visibility", "sector", "stage", "source", "country_name")
    search_fields = ("code", "title", "country_name", "owner__email")
    list_select_related = ("owner",)
    list_per_page = 50
    autocomplete_fields = ("owner",)
    readonly_fields = ("submitted_at", "published_at", "created", "updated", json_view("source_info", "source details"))
    inlines = [IndicatorInline, DocumentInline]
    actions = ["make_shared", "make_private"]
    fieldsets = (
        ("Project", {"fields": ("code", "title", "country_name", "country_iso3", "location", "sector", "stage", "hub", "otl",
                                "start_date", "end_date")}),
        ("Review", {"fields": ("status", "visibility", "review_comment", "owner", "submitted_at", "published_at")}),
        ("Themes and components", {"classes": ("collapse",), "fields": ("themes", "components")}),
        ("Record", {"classes": ("collapse",), "fields": ("source", readonly_fields[-1], "created", "updated")}),
    )

    @admin.display(description="visibility", ordering="visibility")
    def visible_to(self, obj):
        return "Shared" if obj.visibility == "shared" else "Private"

    def _set_visibility(self, request, queryset, value):
        count = 0
        for project in queryset.exclude(visibility=value):
            project.visibility = value
            project.save(update_fields=["visibility", "updated"])
            self._log_visibility(request, project)
            self.log_change(request, project, f"Visibility changed to {project.get_visibility_display()}.")
            count += 1
        self.message_user(request, f"{count} project(s) changed.")

    @staticmethod
    def _log_visibility(request, project):
        ProjectLog.objects.create(project=project, user=request.user, action="visibility changed",
                                  detail={"visibility": project.visibility, "from": "administration"})

    @admin.action(description="Share with GEIDA users (once published)", permissions=["change"])
    def make_shared(self, request, queryset):
        self._set_visibility(request, queryset, "shared")

    @admin.action(description="Make private", permissions=["change"])
    def make_private(self, request, queryset):
        self._set_visibility(request, queryset, "private")

    def save_model(self, request, obj, form, change):
        """A status changed here is dated and kept in the project's history, as on the site."""
        moved = change and "status" in form.changed_data
        if moved and obj.status == "review":
            obj.submitted_at = timezone.now()
        elif moved and obj.status == "published":
            obj.published_at = timezone.now()
        super().save_model(request, obj, form, change)
        if change and "visibility" in form.changed_data:
            self._log_visibility(request, obj)
        if moved:
            action = {"review": "submitted", "published": "published", "draft": "returned"}[obj.status]
            ProjectLog.objects.create(project=obj, user=request.user, action=action, detail={"from": "administration"})


@admin.register(ProjectArea)
class ProjectAreaAdmin(JSONFormsMixin, GISModelAdmin):
    list_display = ("project", "method", "km2", "source_name", "updated")
    list_filter = ("method",)
    search_fields = ("project__code", "project__title")
    list_select_related = ("project",)
    autocomplete_fields = ("project",)
    readonly_fields = ("updated",)

    @admin.display(description="area (km²)", ordering="area_km2")
    def km2(self, obj):
        return f"{obj.area_km2:,.0f}"

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        # Boundaries can be megabytes: only load them on the area's own page.
        return qs if request.resolver_match and request.resolver_match.kwargs.get("object_id") else qs.defer("geom")


@admin.register(Indicator)
class IndicatorAdmin(admin.ModelAdmin):
    list_display = ("statement", "project", "level", "cri", "unit", "target_value", "target_year")
    list_filter = ("level", "tier", "geo_role")
    search_fields = ("statement", "project__code", "project__title", "cri__code")
    list_select_related = ("project", "cri")
    autocomplete_fields = ("project", "cri")


@admin.register(ProjectDocument)
class ProjectDocumentAdmin(admin.ModelAdmin):
    list_display = ("name", "project", "doc_type", "url")
    list_filter = ("doc_type",)
    search_fields = ("title", "url", "project__code")
    list_select_related = ("project",)
    autocomplete_fields = ("project",)

    @admin.display(description="title", ordering="title")
    def name(self, obj):
        return obj.title or obj.get_doc_type_display()


@admin.register(CRI)
class CRIAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "unit", "group_name", "geida_role")
    list_filter = ("group_name", "geida_role")
    search_fields = ("code", "name")


@admin.register(ProjectLog)
class ProjectLogAdmin(ReadOnlyAdmin):
    list_display = ("created", "project", "action", "user")
    list_filter = ("action",)
    search_fields = ("project__code", "project__title", "user__email")
    date_hierarchy = "created"
    list_select_related = ("project", "user")
    fields = readonly_fields = ("created", "project", "action", "user", json_view("detail"))


@admin.register(MapTemplate)
class MapTemplateAdmin(JSONFormsMixin, admin.ModelAdmin):
    list_display = ("name", "user", "saved")
    search_fields = ("name", "user__email")
    autocomplete_fields = ("user",)


@admin.register(MapLayout)
class MapLayoutAdmin(JSONFormsMixin, admin.ModelAdmin):
    list_display = ("project", "user", "updated")
    search_fields = ("project__code", "user__email")
    autocomplete_fields = ("project", "user")


@admin.register(MapSettings)
class MapSettingsAdmin(admin.ModelAdmin):
    list_display = ("user", "dpi")
    search_fields = ("user__email", "user__username")
    autocomplete_fields = ("user",)
