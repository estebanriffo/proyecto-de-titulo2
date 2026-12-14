from unittest.mock import patch, Mock
import httpx2
from django.core.mail import EmailMultiAlternatives, EmailMessage
from django.test import SimpleTestCase, override_settings
from accounts.backends.resend import EmailBackend, ResendDeliveryError


@override_settings(RESEND_API_KEY="fictitious-key", EMAIL_TIMEOUT=4)
class ResendTests(SimpleTestCase):
    def message(self):
        message = EmailMultiAlternatives("Invitación", "Texto ficticio", "demo@example.test", ["adult@example.test"])
        message.attach_alternative("<p>Texto ficticio</p>", "text/html")
        return message

    @patch("accounts.backends.resend.httpx2.Client")
    def test_delivery_uses_https_headers_body_and_timeout(self, client):
        transport = client.return_value.__enter__.return_value
        transport.post.return_value = Mock(status_code=200, json=lambda: {"id": "fake-id"})
        self.assertEqual(EmailBackend().send_messages([self.message()]), 1)
        client.assert_called_once_with(timeout=4, follow_redirects=False)
        args, kwargs = transport.post.call_args
        self.assertEqual(args, ("https://api.resend.com/emails",))
        self.assertEqual(kwargs["json"]["to"], ["adult@example.test"])
        self.assertEqual(kwargs["json"]["html"], "<p>Texto ficticio</p>")
        self.assertIn("User-Agent", kwargs["headers"])

    @patch("accounts.backends.resend.httpx2.Client")
    def test_rejection_limits_and_ambiguous_delivery_are_distinct(self, client):
        transport = client.return_value.__enter__.return_value
        for status, code in ((401,"credentials"),(403,"credentials"),(429,"quota"),(500,"uncertain"),(400,"rejected")):
            with self.subTest(status=status):
                transport.post.return_value = Mock(status_code=status)
                with self.assertRaises(ResendDeliveryError) as result:
                    EmailBackend().send_messages([self.message()])
                self.assertEqual(result.exception.code, code)
                self.assertNotIn("fictitious-key", str(result.exception))
        transport.post.side_effect = httpx2.ReadTimeout("secret-response")
        with self.assertRaises(ResendDeliveryError) as result:
            EmailBackend().send_messages([self.message()])
        self.assertEqual(result.exception.code,"uncertain")
        self.assertNotIn("secret-response", str(result.exception))

    @patch("accounts.backends.resend.httpx2.Client")
    def test_success_without_identifier_is_uncertain_and_no_retry(self, client):
        transport = client.return_value.__enter__.return_value
        transport.post.return_value = Mock(status_code=200, json=lambda: {})
        self.assertEqual(EmailBackend(fail_silently=True).send_messages([self.message()]), 0)
        self.assertEqual(transport.post.call_count, 1)

    @patch("accounts.backends.resend.httpx2.Client")
    def test_sandbox_recipient_is_not_misreported_as_bad_key(self, client):
        transport = client.return_value.__enter__.return_value
        transport.post.return_value = Mock(status_code=403,json=lambda: {
            "message":"You can only send testing emails to your own email address (private@example.test)."})
        with self.assertRaises(ResendDeliveryError) as result:
            EmailBackend().send_messages([self.message()])
        self.assertEqual(result.exception.code,"test_recipient")
        self.assertNotIn("private@example.test",str(result.exception))

    @override_settings(RESEND_API_KEY="")
    @patch("accounts.backends.resend.httpx2.Client")
    def test_missing_configuration_never_calls_network(self, client):
        with self.assertRaises(ResendDeliveryError):
            EmailBackend().send_messages([self.message()])
        client.assert_not_called()
