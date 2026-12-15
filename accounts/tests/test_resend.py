from unittest.mock import patch, Mock
import base64
import io
from PIL import Image
import httpx2
from django.core.mail import EmailMultiAlternatives, EmailMessage
from django.test import SimpleTestCase, override_settings
from accounts.backends.resend import EmailBackend, ResendDeliveryError


@override_settings(RESEND_API_KEY="fictitious-key", EMAIL_TIMEOUT=4)
class ResendTests(SimpleTestCase):
    @patch("accounts.backends.resend.httpx2.Client")
    def test_allowed_attachments_encoded_and_reply_to_kept(self, client):
        transport = client.return_value.__enter__.return_value
        transport.post.return_value = Mock(status_code=200, json=lambda: {"id": "fake-id"})
        for fmt, mime, ext in (("PNG", "image/png", "png"), ("JPEG", "image/jpeg", "jpg"), ("WEBP", "image/webp", "webp")):
            content = io.BytesIO(); Image.new("RGB", (10, 10)).save(content, fmt)
            message = self.message(); message.reply_to = ["requester@example.test"]
            message.attach("private-original.exe", content.getvalue(), mime)
            self.assertEqual(EmailBackend().send_messages([message]), 1)
            data = transport.post.call_args.kwargs["json"]
            self.assertEqual(data["reply_to"], ["requester@example.test"])
            self.assertEqual(data["attachments"][0]["filename"], "captura-soporte." + ext)
            self.assertEqual(base64.b64decode(data["attachments"][0]["content"]), content.getvalue())

    @patch("accounts.backends.resend.httpx2.Client")
    def test_invalid_attachments_and_arbitrary_headers_rejected_without_network(self, client):
        content = io.BytesIO(); Image.new("RGB", (10, 10)).save(content, "PNG")
        for value, mime in ((b"MZprivate", "image/png"), (content.getvalue(), "image/jpeg"),
                (b"x" * (5*1024*1024+1), "image/png"), (b"<html>private</html>", "text/html")):
            message = self.message(); message.attach("private.png", value, mime)
            with self.assertRaises(ResendDeliveryError): EmailBackend().send_messages([message])
        message = self.message(); message.extra_headers = {"X-Custom": "private"}
        with self.assertRaises(ResendDeliveryError): EmailBackend().send_messages([message])
        message = self.message()
        for _ in range(2): message.attach("private.png", content.getvalue(), "image/png")
        with self.assertRaises(ResendDeliveryError): EmailBackend().send_messages([message])
        client.assert_not_called()

    @patch("accounts.backends.resend.httpx2.Client")
    def test_header_injection_rejected_before_transport(self, client):
        message = self.message(); message.subject = "Soporte\r\nBcc: other@example.test"
        with self.assertRaises(ValueError): EmailBackend().send_messages([message])
        client.assert_not_called()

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
