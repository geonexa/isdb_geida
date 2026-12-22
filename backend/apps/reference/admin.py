from django.contrib import admin

from apps.core.admin_ui import ReadOnlyAdmin, json_view, status_pill

from .models import ReferenceDataset


@admin.register(ReferenceDataset)
class ReferenceDatasetAdmin(ReadOnlyAdmin):
    list_display = ("title", "dataset", "catalog", "version", status_pill(), "rows", "loaded", "loaded_by")
    list_filter = ("catalog", "status", "dataset")
    search_fields = ("dataset", "title", "folder")
    fieldsets = (
        ("Dataset", {"fields": ("title", "dataset", "catalog", "version", status_pill(), "rows", "table", "loaded", "loaded_by")}),
        ("Check", {"fields": ("report", "folder", "fingerprint")}),
        ("Details", {"classes": ("collapse",), "fields": (json_view("files"), json_view("features"), json_view("source"))}),
    )
    readonly_fields = tuple(f for _, s in fieldsets for f in s["fields"])
