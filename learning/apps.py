from django.apps import AppConfig


class LearningConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "learning"
    verbose_name = "Resultados y análisis pedagógico"

    def ready(self):
        from . import signals  # noqa: F401
