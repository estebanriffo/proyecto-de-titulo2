from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.checks import Error, Tags, register

POSITIVE_SETTINGS = (
    "GEMINI_TIMEOUT_SECONDS",
    "GEMINI_MAX_OUTPUT_TOKENS",
    "GEMINI_REQUESTS_PER_MINUTE",
    "GEMINI_REQUESTS_PER_DAY",
    "LEARNING_RETENTION_DAYS",
    "LEARNING_ANALYSIS_HISTORY_LIMIT",
    "LEARNING_ANALYSIS_ACTIVITY_LIMIT",
    "LEARNING_ANALYSIS_POLL_SECONDS",
    "LEARNING_ANALYSIS_LEASE_SECONDS",
)


@register(Tags.compatibility)
def check_ai_configuration(app_configs, **kwargs):
    errors = []
    for name in ("GEMINI_THINKING_LEVEL", "GEMINI_ANALYSIS_THINKING_LEVEL"):
        level = getattr(settings, name)
        if not isinstance(level, str) or level not in {"", "minimal", "low", "medium", "high", "xhigh"}:
            errors.append(Error(
                f"{name} debe ser vacío, minimal, low, medium, high o xhigh; comprueba la compatibilidad del modelo.",
                id="adaptations.E009",
            ))
    valid_numbers = set()
    for name in POSITIVE_SETTINGS:
        value = getattr(settings, name)
        if type(value) is not int or value <= 0:
            errors.append(Error(f"{name} debe ser un entero positivo.", id="adaptations.E001"))
        else:
            valid_numbers.add(name)
    if {"GEMINI_TIMEOUT_SECONDS", "LEARNING_ANALYSIS_LEASE_SECONDS"} <= valid_numbers:
        if settings.LEARNING_ANALYSIS_LEASE_SECONDS <= settings.GEMINI_TIMEOUT_SECONDS:
            errors.append(Error(
                "LEARNING_ANALYSIS_LEASE_SECONDS debe superar GEMINI_TIMEOUT_SECONDS.",
                id="adaptations.E002",
            ))
    if "GEMINI_TIMEOUT_SECONDS" in valid_numbers and settings.GEMINI_TIMEOUT_SECONDS >= 90:
        errors.append(Error("GEMINI_TIMEOUT_SECONDS debe ser menor que la reserva de adaptación de 90 segundos.", id="adaptations.E008"))
    if not settings.GEMINI_ENABLED:
        return errors
    if settings.GEMINI_BACKEND not in {"developer", "cloud"}:
        errors.append(Error(
            "Configura GEMINI_BACKEND como developer o cloud al habilitar Gemini.",
            id="adaptations.E003",
        ))
    if not settings.GEMINI_MODEL:
        errors.append(Error("Configura GEMINI_MODEL al habilitar Gemini.", id="adaptations.E004"))
    if settings.GEMINI_BACKEND == "developer" and not settings.GEMINI_API_KEY.strip():
        errors.append(Error(
            "Configura GEMINI_API_KEY para la modalidad developer.", id="adaptations.E005",
        ))
    if settings.GEMINI_BACKEND == "cloud":
        for name in ("GOOGLE_CLOUD_PROJECT", "GOOGLE_CLOUD_LOCATION"):
            if not getattr(settings, name):
                errors.append(Error(
                    f"Configura {name} para la modalidad cloud.", id="adaptations.E006",
                ))
    return errors


@register(Tags.security)
def check_private_storage(app_configs, **kwargs):
    public_roots = [settings.MEDIA_ROOT, settings.STATIC_ROOT]
    public_roots.extend(
        entry[1] if isinstance(entry, (tuple, list)) else entry
        for entry in settings.STATICFILES_DIRS
    )
    public_roots.extend(Path(app.path) / "static" for app in apps.get_app_configs())
    private_root = Path(settings.ADAPTATION_STORAGE_ROOT).resolve()
    if any(private_root.is_relative_to(Path(root).resolve()) for root in public_roots if root):
        return [Error(
            "ADAPTATION_STORAGE_ROOT debe estar fuera de los directorios públicos de medios y estáticos.",
            id="adaptations.E007",
        )]
    return []
