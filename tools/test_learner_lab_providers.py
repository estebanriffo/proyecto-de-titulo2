import unittest

from deploy.learner_lab.configure_providers import update_configuration, validate_key


class ProviderConfigurationTests(unittest.TestCase):
    resend = "re_" + "x" * 24
    gemini = "AIza" + "y" * 30

    def test_preserves_identity_database_address_and_converter(self):
        existing = ("# entorno privado\nSECRET_KEY=fake\nDATABASE_URL=postgresql:///aprendo\n"
                    "SITE_URL=https://44.214.143.135\nDOCUMENT_CONVERTER_IMAGE=sha256:fake\n")
        result = update_configuration(existing, self.resend, self.gemini)
        self.assertTrue(result.startswith(existing))
        self.assertIn("GEMINI_ENABLED=True\n", result)
        self.assertIn("ADAPTATION_ALLOW_SIMULATED_PROVIDER=False\n", result)

    def test_replaces_duplicate_old_credentials_and_is_idempotent(self):
        existing = "RESEND_API_KEY=old\nRESEND_API_KEY=older\nGEMINI_API_KEY=old\nGEMINI_ENABLED=False\n"
        result = update_configuration(existing, self.resend, self.gemini)
        self.assertEqual(result.count("RESEND_API_KEY="), 1)
        self.assertNotIn("=old", result)
        self.assertEqual(update_configuration(result, self.resend, self.gemini), result)

    def test_invalid_secret_is_rejected_without_echoing_it(self):
        for key in ("", "short", "secret with spaces and many letters", "x" * 20 + "\nDEBUG=True",
                    "GEMINI_API_KEY=" + self.gemini, "x" * 20 + '"', "x" * 257):
            with self.subTest(length=len(key)), self.assertRaises(ValueError) as caught:
                validate_key(key)
            if key:
                self.assertNotIn(key, str(caught.exception))

    def test_test_sender_and_backend_are_configured_without_changing_debug(self):
        result = update_configuration("DEBUG=False\n", self.resend, self.gemini)
        self.assertIn("DEBUG=False\n", result)
        self.assertIn("EMAIL_BACKEND=accounts.backends.resend.EmailBackend\n", result)
        self.assertIn("DEFAULT_FROM_EMAIL=Aprendo a mi Ritmo <onboarding@resend.dev>\n", result)
        self.assertIn("GEMINI_BACKEND=developer\n", result)


if __name__ == "__main__":
    unittest.main()
