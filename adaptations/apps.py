from django.apps import AppConfig


class AdaptationsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "adaptations"
    verbose_name = "Adaptación de actividades"

    def ready(self):
        from . import checks  # noqa: F401
        from . import signals  # noqa: F401
