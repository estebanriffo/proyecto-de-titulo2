"""Validación del perfil de despliegue sin base de datos ni credenciales reales."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import unittest


class LearnerLabSettingsTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.environment = {**os.environ,
            "DEBUG": "False", "SECRET_KEY": secrets.token_urlsafe(64),
            "ALLOWED_HOSTS": "demo.aprendo.example", "SITE_URL": "https://demo.aprendo.example",
            "DATABASE_URL": "postgresql://example:fake@127.0.0.1:1/unused",
            "GEMINI_ENABLED": "False", "GEMINI_API_KEY": "", "RESEND_API_KEY": "",
            "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend",
            "APRENDO_DATA_ROOT": str(self.root / "data"),
            "APRENDO_STATIC_ROOT": str(self.root / "static"),
        }

    def load(self, **changes):
        return subprocess.run([sys.executable, "-c",
            "import json; from config import learner_lab_settings as s; "
            "print(json.dumps({'debug':s.DEBUG,'redirect':s.SECURE_SSL_REDIRECT,"
            "'session_secure':s.SESSION_COOKIE_SECURE,'csrf_secure':s.CSRF_COOKIE_SECURE,"
            "'private':str(s.ADAPTATION_STORAGE_ROOT),'static':str(s.STATIC_ROOT),"
            "'upload_permissions':s.FILE_UPLOAD_PERMISSIONS,"
            "'static_permissions':s.STORAGES['staticfiles']['OPTIONS']['file_permissions_mode']}))"],
            env={**self.environment, **changes}, capture_output=True, text=True,
            cwd=Path(__file__).resolve().parent.parent)

    def test_valid_profile_keeps_https_and_private_files(self):
        result = self.load()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertFalse(data["debug"])
        self.assertTrue(data["redirect"] and data["session_secure"] and data["csrf_secure"])
        self.assertTrue(Path(data["private"]).is_relative_to(self.root / "data"))
        self.assertFalse(Path(data["private"]).is_relative_to(Path(data["static"])))
        self.assertEqual(data["upload_permissions"], 0o660)
        self.assertEqual(data["static_permissions"], 0o644)

    def test_debug_cannot_be_enabled_accidentally(self):
        self.assertNotEqual(self.load(DEBUG="True").returncode, 0)

    def test_http_origin_is_rejected(self):
        self.assertNotEqual(self.load(SITE_URL="http://demo.aprendo.example").returncode, 0)

    def test_static_ancestor_of_private_data_is_rejected(self):
        self.assertNotEqual(self.load(APRENDO_STATIC_ROOT=str(self.root)).returncode, 0)

    def test_static_under_private_data_is_rejected(self):
        self.assertNotEqual(self.load(APRENDO_STATIC_ROOT=str(self.root / "data/static")).returncode, 0)

    def test_relative_private_root_is_rejected(self):
        self.assertNotEqual(self.load(APRENDO_DATA_ROOT="relative-data").returncode, 0)


if __name__ == "__main__":
    unittest.main()
