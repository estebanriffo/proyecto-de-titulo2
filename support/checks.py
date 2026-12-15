from django.conf import settings
from django.core.checks import Error, register


@register()
def support_settings(app_configs, **kwargs):
    errors = []
    for name in ("SUPPORT_REQUESTS_PER_HOUR", "SUPPORT_REQUESTS_PER_DAY", "SUPPORT_METADATA_RETENTION_DAYS"):
        value = getattr(settings, name)
        if type(value) is not int or value < 1:
            errors.append(Error(f"{name} debe ser un entero positivo.", id="support.E001"))
    return errors
