from django.apps import AppConfig


class ToolboxConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.toolbox"
    verbose_name = "Processing toolbox"

    def ready(self):
        from apps.core.files import delete_with_record
        from .models import ToolRun, ToolUpload
        delete_with_record(ToolRun, lambda r: r.workdir)
        delete_with_record(ToolUpload, lambda u: u.folder)
