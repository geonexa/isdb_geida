from django.apps import AppConfig


class ReportsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.reports"
    verbose_name = "Project reports"

    def ready(self):
        from apps.core.files import delete_with_record
        from .models import Report, ReportVersion, report_root
        delete_with_record(Report, lambda r: r.folder)
        # Not version.folder: with its report deleted too, version.report can no longer be read.
        delete_with_record(ReportVersion, lambda v: report_root() / str(v.report_id) / f"v{v.number}")
