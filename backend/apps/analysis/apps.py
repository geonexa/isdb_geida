from django.apps import AppConfig


class AnalysisConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.analysis"
    verbose_name = "Analysis modules"

    def ready(self):
        from apps.core.files import delete_with_record
        from .models import ModuleRun
        delete_with_record(ModuleRun, lambda r: r.workdir)
