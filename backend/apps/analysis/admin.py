from django.contrib import admin
from django.utils import timezone

from apps.core.admin_ui import JSONFormsMixin, ReadOnlyAdmin, json_view, status_pill

from .models import Evidence, Module, ModuleRun


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    """Synced from backend/analyses/: only "active" is set here."""
    list_display = ("title", "id", "version", "status", "active", "synced")
    list_filter = ("active", "status")
    search_fields = ("id", "title", "question")
    fields = ("title", "id", "version", "status", "question", "active", "synced", json_view("manifest"))
    readonly_fields = tuple(f for f in fields if f != "active")

    def has_add_permission(self, request):
        return False


@admin.register(ModuleRun)
class ModuleRunAdmin(ReadOnlyAdmin):
    list_display = ("id", "project", "module", "phase", status_pill(), "created_by", "created", "finished")
    list_filter = ("status", "phase", "module")
    search_fields = ("project__code", "project__title", "module__title", "created_by__email")
    list_select_related = ("project", "module", "created_by")
    date_hierarchy = "created"
    fieldsets = (
        ("Run", {"fields": ("project", "module", "module_version", "phase", status_pill(), "progress", "created_by",
                            "created", "started", "finished")}),
        ("Result", {"fields": ("summary", "error")}),
        ("Settings and log", {"classes": ("collapse",),
                              "fields": (json_view("params", "settings"), "log", json_view("outputs"), json_view("datasets"))}),
    )
    readonly_fields = tuple(f for _, s in fieldsets for f in s["fields"])

    actions = ["cancel_stuck"]

    @admin.action(description="Mark stuck runs as cancelled", permissions=["delete"])
    def cancel_stuck(self, request, queryset):
        n = queryset.filter(status__in=["queued", "running"]).update(status="cancelled", finished=timezone.now())
        self.message_user(request, f"{n} run(s) marked as cancelled. Finished runs were left as they are.")

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs if request.resolver_match and request.resolver_match.kwargs.get("object_id") else qs.defer("log", "outputs", "datasets")


@admin.register(Evidence)
class EvidenceAdmin(JSONFormsMixin, admin.ModelAdmin):
    list_display = ("label", "project", "cri_code", "value", "unit", "role", status_pill(), "created")
    list_filter = ("status", "role", "cri_code")
    search_fields = ("label", "project__code", "cri_code")
    list_select_related = ("project",)
    autocomplete_fields = ("project", "run", "indicator", "reviewed_by")
