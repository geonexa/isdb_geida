"""Small pieces shared by the apps' admin.py files."""
import json

from django import forms
from django.contrib import admin
from django.db import models
from django.utils.html import format_html

TONES = {
    "good": ("done", "published", "accepted", "loaded", "active"),
    "busy": ("queued", "running", "building", "review", "proposed", "unverified"),
    "bad": ("failed", "rejected", "deactivated"),
}


def pill(value, label):
    tone = next((t for t, values in TONES.items() if value in values), "plain")
    return format_html('<span class="pill pill-{}">{}</span>', tone, label)


def status_pill(field="status"):
    """A list column showing a choices field as a coloured label."""
    @admin.display(description=field.replace("_", " "), ordering=field)
    def column(obj):
        return pill(getattr(obj, field), getattr(obj, f"get_{field}_display")())
    column.__name__ = f"{field}_label"
    return column


@admin.display(description="size", ordering="size_bytes")
def size(obj):
    n = float(obj.size_bytes or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024


def json_view(field, title=None):
    """A read-only, indented view of a JSON field."""
    @admin.display(description=title or field.replace("_", " "))
    def column(obj):
        value = getattr(obj, field)
        if value in (None, "", [], {}):
            return "-"
        text = json.dumps(value, indent=2, ensure_ascii=False, default=str)
        if len(text) > 50_000:
            text = text[:50_000] + "\n… (shortened)"
        return format_html('<pre class="json">{}</pre>', text)
    column.__name__ = f"{field}_view"
    return column


class JSONFormField(forms.JSONField):
    """An editable JSON field that may be empty ({} or []) and keeps its kind: a list stays a list."""

    def __init__(self, *args, empty=dict, **kwargs):
        super().__init__(*args, **(kwargs | {"required": False}))
        self.empty = empty

    def clean(self, value):
        value = super().clean(value)
        if value is None:
            return self.empty()
        kind = type(self.empty())
        if not isinstance(value, kind):
            raise forms.ValidationError("Enter a list: [ … ]." if kind is list else "Enter an object: { … }.")
        return value


class JSONFormsMixin:
    """For admin classes with editable JSON fields."""

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, models.JSONField) and not db_field.null:
            empty = db_field.default if db_field.has_default() else dict
            kwargs |= {"form_class": JSONFormField, "empty": empty}
        return super().formfield_for_dbfield(db_field, request, **kwargs)


class ReadOnlyAdmin(admin.ModelAdmin):
    """Records GEIDA writes itself: they can be read, and deleted where allowed, but not typed in or changed."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
