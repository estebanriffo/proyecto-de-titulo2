import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from deploy.learner_lab.configure_providers import read_key, update_configuration, validate_key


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

    def test_swapped_provider_credentials_are_rejected(self):
        with self.assertRaises(ValueError):
            update_configuration("DEBUG=False\n", self.gemini, self.resend)

    def test_google_authorization_key_is_accepted_without_changing_it(self):
        key = "AQ." + "aB8_" * 12 + "-x"
        result = update_configuration("DEBUG=False\n", self.resend, key)
        self.assertIn("GEMINI_API_KEY=" + key + "\n", result)

    def test_auth_key_prompt_accepts_new_format_on_first_try(self):
        key = "AQ." + "x" * 50
        with patch("deploy.learner_lab.configure_providers.getpass.getpass", return_value=key) as prompt:
            self.assertEqual(read_key("GEMINI_API_KEY", ("AIza", "AQ.")), key)
        self.assertEqual(prompt.call_count, 1)

    def test_dot_does_not_allow_a_google_key_to_be_used_as_resend(self):
        with self.assertRaises(ValueError):
            update_configuration("DEBUG=False\n", "AQ." + "x" * 50, self.gemini)

    def test_wrong_provider_can_be_corrected_without_echoing_the_key(self):
        output = StringIO()
        with patch("deploy.learner_lab.configure_providers.getpass.getpass",
                   side_effect=[self.gemini, self.resend]) as prompt, redirect_stdout(output):
            self.assertEqual(read_key("RESEND_API_KEY", "re_"), self.resend)
        self.assertEqual(prompt.call_count, 2)
        self.assertIn("Vuelve a pegarla", output.getvalue())
        self.assertNotIn(self.gemini, output.getvalue())
        self.assertNotIn(self.resend, output.getvalue())

    def test_cancel_during_correction_does_not_continue(self):
        with patch("deploy.learner_lab.configure_providers.getpass.getpass",
                   side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            read_key("RESEND_API_KEY", "re_")


if __name__ == "__main__":
    unittest.main()
