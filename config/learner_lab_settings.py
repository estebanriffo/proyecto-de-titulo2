"""Perfil HTTPS para una demostración en EC2; no modifica el entorno local."""
from .settings import *

if DEBUG:
    raise ImproperlyConfigured("Learner Lab requiere DEBUG=False.")

DATA_ROOT = Path(env.str("APRENDO_DATA_ROOT", default="/var/lib/aprendo"))
if not DATA_ROOT.is_absolute():
    raise ImproperlyConfigured("APRENDO_DATA_ROOT debe ser una ruta absoluta privada.")
STATIC_ROOT = Path(env.str("APRENDO_STATIC_ROOT", default="/var/www/aprendo/static"))
if (not STATIC_ROOT.is_absolute()
        or DATA_ROOT.resolve().is_relative_to(STATIC_ROOT.resolve())
        or STATIC_ROOT.resolve().is_relative_to(DATA_ROOT.resolve())):
    raise ImproperlyConfigured("Los estáticos y los datos privados requieren rutas absolutas separadas.")
MEDIA_ROOT = DATA_ROOT / "media"
GODOT_ACTIVITIES_ROOT = DATA_ROOT / "activities"
ADAPTATION_STORAGE_ROOT = DATA_ROOT / "sources"
GODOT_TEMPLATE_ROOT = DATA_ROOT / "godot-templates"
CSRF_TRUSTED_ORIGINS = [SITE_URL]
DATABASES["default"]["CONN_MAX_AGE"] = 60
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
DATABASES["default"].setdefault("OPTIONS", {})["connect_timeout"] = 5
FILE_UPLOAD_PERMISSIONS = 0o660
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o770
# Los estáticos son públicos y Caddy debe poder leerlos. Estos permisos no se
# aplican a originales, representaciones ni paquetes privados.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        "OPTIONS": {"file_permissions_mode": 0o644, "directory_permissions_mode": 0o755},
    },
}
# Waitress acepta X-Forwarded-Proto solo del proxy de loopback y normaliza
# wsgi.url_scheme. No confiar aquí en cabeceras que lleguen de Internet.
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=3600)
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
