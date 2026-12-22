from django.contrib import admin

from apps.core.admin_ui import ReadOnlyAdmin, json_view, size, status_pill

from .models import Report, ReportVersion


class VersionInline(admin.TabularInline):
    model = ReportVersion
    fields = ("number", status_pill(), "pages", size, "created_by", "created", "finished")
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "author", "shared", "updated")
    search_fields = ("title", "project__code", "author__email")
    list_select_related = ("project", "author")
    autocomplete_fields = ("project", "author")
    # The share link's secret is not shown: anyone holding it can open the report.
    fields = ("title", "subtitle", "project", "author", "shared", "share_expires", "created", "updated", json_view("content"))
    readonly_fields = ("shared", "created", "updated", fields[-1])
    inlines = [VersionInline]

    def has_add_permission(self, request):
        return False

    @admin.display(boolean=True, description="shared by link")
    def shared(self, obj):
        return obj.share_active


@admin.register(ReportVersion)
class ReportVersionAdmin(ReadOnlyAdmin):
    list_display = ("report", "number", status_pill(), "pages", size, "created_by", "created")
    list_filter = ("status",)
    search_fields = ("report__title", "report__project__code")
    list_select_related = ("report", "created_by")
    fields = readonly_fields = ("report", "number", status_pill(), "error", "pages", size, "created_by", "created", "finished")

    def get_queryset(self, request):
        return super().get_queryset(request).defer("snapshot")
