from django.contrib import admin

from apps.core.admin_ui import ReadOnlyAdmin, json_view, size, status_pill

from .models import ToolRun, ToolUpload


@admin.register(ToolRun)
class ToolRunAdmin(ReadOnlyAdmin):
    list_display = ("id", "name", "project", "tool_title", status_pill(), "created_by", "created", size)
    list_filter = ("status", "tool_title")
    search_fields = ("project__code", "name", "tool", "tool_title", "created_by__email")
    list_select_related = ("project", "created_by")
    date_hierarchy = "created"
    fieldsets = (
        ("Run", {"fields": ("project", "tool_title", "tool", "engine", "name", status_pill(), "created_by", "created", "started",
                            "finished", size)}),
        ("Result", {"fields": ("error", json_view("report"))}),
        ("Settings and log", {"classes": ("collapse",),
                              "fields": (json_view("params", "settings"), json_view("inputs"), json_view("outputs"), "log")}),
    )
    readonly_fields = tuple(f for _, s in fieldsets for f in s["fields"])


@admin.register(ToolUpload)
class ToolUploadAdmin(ReadOnlyAdmin):
    list_display = ("name", "project", "kind", "created_by", "created", size)
    list_filter = ("kind",)
    search_fields = ("name", "project__code", "created_by__email")
    list_select_related = ("project", "created_by")
    fields = readonly_fields = ("name", "project", "kind", "file", size, "created_by", "created", json_view("info"))
