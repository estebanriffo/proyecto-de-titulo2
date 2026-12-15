import io
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.core import mail
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile, TemporaryUploadedFile
from django.core.management import call_command
from django.db import transaction
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.datastructures import MultiValueDict
from PIL import Image, PngImagePlugin

from accounts.backends.resend import ResendDeliveryError
from accounts.models import User
from support.forms import ContactForm
from support.images import MAX_IMAGE_BYTES, normalize_image
from support.models import SupportSubmission
from support.services import issue_token, read_token, send_support, submission_status


def picture(fmt="PNG", size=(32, 24)):
    output = io.BytesIO()
    Image.new("RGB", size, "#22635e").save(output, fmt)
    return output.getvalue()


def upload(data=None, name="captura.png"):
    return SimpleUploadedFile(name, picture() if data is None else data, content_type="application/octet-stream")


class ImageTests(SimpleTestCase):
    def test_allowed_formats_use_actual_content_and_remove_original_names(self):
        for fmt, mime in (("PNG", "image/png"), ("JPEG", "image/jpeg"), ("WEBP", "image/webp")):
            with self.subTest(fmt=fmt):
                result = normalize_image(upload(picture(fmt), "nombre-privado.exe"))
                self.assertEqual(result.mimetype, mime)
                self.assertTrue(result.filename.startswith("captura-soporte."))
                with Image.open(io.BytesIO(result.content)) as image:
                    self.assertEqual(image.size, (32, 24))
                    self.assertEqual(image.format, fmt)
                    self.assertFalse(image.getexif())

    def test_metadata_removed_and_orientation_normalized(self):
        png = io.BytesIO(); info = PngImagePlugin.PngInfo(); info.add_text("private", "do-not-retain")
        Image.new("RGB", (40, 20)).save(png, "PNG", pnginfo=info)
        result = normalize_image(upload(png.getvalue()))
        self.assertNotIn(b"do-not-retain", result.content)
        jpeg = io.BytesIO(); exif = Image.Exif(); exif[274] = 6; exif[270] = "private-caption"
        Image.new("RGB", (40, 20)).save(jpeg, "JPEG", exif=exif)
        result = normalize_image(upload(jpeg.getvalue()))
        with Image.open(io.BytesIO(result.content)) as image:
            self.assertEqual(image.size, (20, 40)); self.assertFalse(image.getexif())

    def test_invalid_empty_unsupported_truncated_and_oversized(self):
        for data in (b"", b"MZexecutable", b"<svg/>", picture("GIF"), picture()[:40], b"x" * (MAX_IMAGE_BYTES + 1)):
            with self.subTest(length=len(data)), self.assertRaises(ValidationError):
                normalize_image(upload(data))

    def test_five_mib_is_inclusive_and_extra_bytes_are_removed(self):
        data = picture()
        normalized = normalize_image(upload(data + b"x" * (MAX_IMAGE_BYTES - len(data))))
        self.assertLess(len(normalized.content), MAX_IMAGE_BYTES)

    def test_pixel_limit_and_animation_rejected(self):
        with self.assertRaisesMessage(ValidationError, "16 megapíxeles"):
            normalize_image(upload(picture(size=(4001, 4000))))
        out = io.BytesIO()
        Image.new("RGB", (20, 20), "red").save(out, "PNG", save_all=True,
            append_images=[Image.new("RGB", (20, 20), "blue")], duration=100)
        with self.assertRaisesMessage(ValidationError, "estática"):
            normalize_image(upload(out.getvalue()))

    def test_disk_upload_is_not_closed_before_django_finishes_request(self):
        file = TemporaryUploadedFile("privado.png", "image/png", len(picture()), None)
        try:
            file.write(picture()); file.seek(0)
            self.assertTrue(normalize_image(file).content)
            self.assertFalse(file.closed)
        finally:
            file.close()

    def test_more_than_one_file_or_other_field_rejected(self):
        for files in (MultiValueDict({"image": [upload(), upload()]}), MultiValueDict({"extra": [upload()]})):
            form = ContactForm({"category": "technical", "message": "Prueba ficticia de soporte", "request_token": "test"}, files)
            self.assertFalse(form.is_valid()); self.assertIn("image", form.errors)


@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", DEFAULT_FROM_EMAIL="support@example.test",
    SUPPORT_TO_EMAIL="company@example.test", SUPPORT_REQUESTS_PER_HOUR=3, SUPPORT_REQUESTS_PER_DAY=10)
class SupportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.users = {}
        for name, roles in {"student": ["estudiante"], "teacher": ["docente"], "admin": ["administrador"],
                "pending": [], "conflict": ["estudiante", "docente"], "unverified": ["estudiante"]}.items():
            user = User.objects.create_user(name + "@support.example", "ClaveFicticia!2026", tutorial_intro_seen=True)
            user.groups.set(Group.objects.filter(name__in=roles))
            EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=name != "unverified")
            cls.users[name] = user

    def setUp(self):
        self.user = self.users["student"]
        self.client.force_login(self.user)
        self.url = reverse("accounts:support")

    def data(self, **changes):
        data = {"request_token": issue_token(self.user), "category": "technical", "message": "Problema ficticio al abrir una página."}
        data.update(changes); return data

    def send(self, **changes):
        return send_support(user=self.user, token=changes.pop("token", issue_token(self.user)),
            category=changes.pop("category", "technical"), message=changes.pop("message", "Problema ficticio de soporte."), **changes)

    def test_three_roles_form_head_navigation_and_no_get_side_effects(self):
        for name in ("student", "teacher", "admin"):
            self.client.force_login(self.users[name])
            response = self.client.get(self.url)
            self.assertContains(response, 'id="support-contact-form"')
            self.assertContains(response, 'enctype="multipart/form-data"')
            self.assertContains(response, 'href="' + self.url + '"')
            self.assertContains(response, 'id="tutorial-panel"')
            self.assertNotContains(response, "Soporte · Solo tutorial")
            self.assertEqual(self.client.head(self.url).content, b"")
            self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertFalse(SupportSubmission.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_anonymous_unverified_pending_and_conflicts_cannot_send(self):
        self.client.logout(); self.assertEqual(self.client.post(self.url, self.data()).status_code, 302)
        for name in ("pending", "conflict", "unverified"):
            self.client.force_login(self.users[name]); response = self.client.post(self.url, self.data())
            self.assertIn(response.status_code, (200, 403))
            self.assertNotContains(response, 'id="support-contact-form"', status_code=response.status_code)
        self.assertFalse(SupportSubmission.objects.exists())

    def test_student_keeps_teacher_and_admin_routes_forbidden(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        for route in ("activities:manage", "adaptations:list", "learning:results", "accounts:invitations"):
            self.assertEqual(self.client.get(reverse(route)).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 403)

    def test_role_email_and_active_rechecked_by_service(self):
        token = issue_token(self.user)
        for change in ("role", "email", "active", "primary_mismatch"):
            with self.subTest(change=change):
                if change == "role": self.user.groups.clear()
                if change == "email": EmailAddress.objects.filter(user=self.user).update(verified=False)
                if change == "active": User.objects.filter(pk=self.user.pk).update(is_active=False)
                if change == "primary_mismatch": EmailAddress.objects.filter(user=self.user).update(email="other@example.test")
                with self.assertRaises(PermissionDenied): self.send(token=token)
                self.user.groups.add(Group.objects.get(name="estudiante"))
                EmailAddress.objects.filter(user=self.user).update(verified=True, email=self.user.email)
                User.objects.filter(pk=self.user.pk).update(is_active=True)

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True); client.force_login(self.user)
        response = client.post(self.url, self.data()); self.assertEqual(response.status_code, 403)
        self.assertFalse(SupportSubmission.objects.exists())

    def test_invalid_fields_and_images_do_not_send_or_reserve(self):
        for changes in ({"category": "bad\r\nBcc:x"}, {"message": " "}, {"message": "x"*3001},
                        {"image": upload(b"broken")}, {"request_token": "forged"}):
            response = self.client.post(self.url, self.data(**changes), HTTP_ACCEPT="application/json")
            self.assertEqual(response.status_code, 400); self.assertFalse(response.json()["ok"])
        self.assertEqual(len(mail.outbox), 0); self.assertFalse(SupportSubmission.objects.exists())

    def test_signed_owner_and_expiration(self):
        token = issue_token(self.user)
        with self.assertRaisesMessage(ValidationError, "verificar"): read_token(self.users["teacher"], token)
        with patch("django.core.signing.time.time", return_value=timezone.now().timestamp()+3602):
            with self.assertRaisesMessage(ValidationError, "venció"): read_token(self.user, token)

    def test_json_success_addresses_attachment_plain_text_and_only_metadata(self):
        message = "Prueba ficticia <b>sin HTML</b>\ntexto conservado."
        data = self.data(message=message, image=upload(), to="attacker@example.test", reply_to="attacker@example.test", submitted_by=self.users["teacher"].pk)
        response = self.client.post(self.url, data, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 200); self.assertEqual(response.json()["status"], "accepted")
        email = mail.outbox[0]
        self.assertEqual(email.to, ["company@example.test"]); self.assertEqual(email.from_email, "support@example.test")
        self.assertEqual(email.reply_to, [self.user.email]); self.assertIn(message, email.body)
        self.assertEqual(len(email.attachments), 1)
        self.assertEqual(email.attachments[0].filename, "captura-soporte.png")
        row = SupportSubmission.objects.get(); self.assertEqual(row.submitted_by, self.user)
        serialized = str(row.__dict__)
        self.assertNotIn(message, serialized); self.assertNotIn("captura", serialized)
        self.assertNotIn(data["request_token"], serialized)
        self.assertNotEqual(response.json()["request_token"], data["request_token"])

    def test_native_success_redirect_refresh_does_not_resend(self):
        data = self.data(); response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 302)
        page = self.client.get(response.url); self.assertContains(page, 'data-open="true"')
        self.assertContains(page, "Tu mensaje se envió correctamente")
        self.assertFalse(page.context["form"].is_bound)
        page = self.client.get(response.url); self.assertNotContains(page, 'data-open="true"')
        self.client.post(self.url, data); self.assertEqual(len(mail.outbox), 1)

    def test_replay_returns_same_row_and_modified_payload_conflicts(self):
        token = issue_token(self.user); row = self.send(token=token)
        self.assertEqual(self.send(token=token).pk, row.pk)
        with self.assertRaisesMessage(ValidationError, "otro envío"): self.send(token=token, message="Contenido ficticio diferente.")
        self.assertEqual(len(mail.outbox), 1)

    def test_quotas_count_failures_but_not_replays(self):
        token = issue_token(self.user)
        with patch("support.services.EmailMessage.send", side_effect=ResendDeliveryError("quota")) as transport:
            for i in range(3): self.send(token=token if i == 0 else issue_token(self.user))
            self.send(token=token)
            with self.assertRaisesMessage(ValidationError, "límite"): self.send()
            self.assertEqual(transport.call_count, 3)

    @override_settings(SUPPORT_REQUESTS_PER_HOUR=20, SUPPORT_REQUESTS_PER_DAY=2)
    def test_daily_quota_independent_of_hourly(self):
        for _ in range(2): self.send()
        with self.assertRaisesMessage(ValidationError, "límite"): self.send()

    def test_configuration_missing_no_provider_or_row(self):
        for settings in ({"SUPPORT_TO_EMAIL": ""}, {"SUPPORT_TO_EMAIL": "bad"},
                         {"EMAIL_BACKEND": "django.core.mail.backends.console.EmailBackend"},
                         {"EMAIL_BACKEND": "accounts.backends.resend.EmailBackend", "RESEND_API_KEY": ""}):
            with self.subTest(settings=settings), override_settings(**settings), patch("support.services.EmailMessage.send") as send:
                page = self.client.get(self.url); self.assertContains(page, "todavía no está configurado")
                self.assertContains(page, 'id="support-submit" disabled')
                response = self.client.post(self.url, self.data()); self.assertEqual(response.status_code, 400)
                send.assert_not_called()
        self.assertFalse(SupportSubmission.objects.exists())

    def test_definitive_rejections_preserve_text_and_new_explicit_attempt_key(self):
        for code in ("credentials", "sender", "test_recipient", "quota", "rejected"):
            with self.subTest(code=code), patch("support.services.EmailMessage.send", side_effect=ResendDeliveryError(code)), override_settings(SUPPORT_REQUESTS_PER_HOUR=20):
                data = self.data(); response = self.client.post(self.url, data, HTTP_ACCEPT="application/json")
                self.assertEqual(response.status_code, 503); self.assertEqual(response.json()["status"], "failed")
                self.assertNotEqual(response.json()["request_token"], data["request_token"])
                self.assertNotIn("data-open", response.content.decode())

    def test_timeout_unknown_preserves_key_and_never_retries(self):
        data = self.data()
        with patch("support.services.EmailMessage.send", side_effect=ResendDeliveryError("uncertain")) as transport:
            response = self.client.post(self.url, data, HTTP_ACCEPT="application/json")
            self.assertEqual(response.status_code, 503); self.assertEqual(response.json()["status"], "unknown")
            self.assertEqual(response.json()["request_token"], data["request_token"])
            self.client.post(self.url, data, HTTP_ACCEPT="application/json")
            self.client.get(response.json()["status_url"]); transport.assert_called_once()

    def test_native_error_keeps_category_and_message(self):
        data = self.data()
        with patch("support.services.EmailMessage.send", side_effect=OSError("private-provider-detail")):
            response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, data["message"], status_code=503)
        self.assertNotContains(response, "private-provider-detail", status_code=503)
        self.assertNotContains(response, 'data-open="true"', status_code=503)
        self.assertContains(response, "vuelve a seleccionar la imagen", status_code=503)

    def test_expired_processing_becomes_unknown_and_late_result_discarded(self):
        def expire(*args, **kwargs):
            SupportSubmission.objects.update(started_at=timezone.now()-timedelta(minutes=2), lease_expires_at=timezone.now()-timedelta(seconds=1))
            return 1
        with patch("support.services.EmailMessage.send", side_effect=expire): row = self.send()
        self.assertEqual(row.status, "unknown")

    def test_status_owner_expiry_and_revocation(self):
        row = self.send(); url = reverse("accounts:support_status", args=[row.pk])
        response = self.client.get(url); self.assertEqual(response.json()["status"], "accepted")
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.client.force_login(self.users["teacher"]); self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.user); self.user.groups.clear(); self.assertEqual(self.client.get(url).status_code, 403)
        self.client.logout(); self.assertEqual(self.client.get(url).status_code, 401)

    def test_expired_metadata_is_not_consultable(self):
        row = self.send()
        SupportSubmission.objects.filter(pk=row.pk).update(started_at=timezone.now()-timedelta(days=9),
            lease_expires_at=timezone.now()-timedelta(days=8), expires_at=timezone.now()-timedelta(days=1))
        self.assertEqual(self.client.get(reverse("accounts:support_status", args=[row.pk])).status_code, 404)

    def test_state_query_expires_processing_without_sending(self):
        row = self.send()
        SupportSubmission.objects.filter(pk=row.pk).update(status="processing", finished_at=None,
            started_at=timezone.now()-timedelta(minutes=2), lease_expires_at=timezone.now()-timedelta(seconds=1))
        with patch("support.services.EmailMessage.send") as send:
            self.assertEqual(submission_status(user=self.user, key=row.pk).status, "unknown"); send.assert_not_called()

    def test_external_transaction_rejected_before_provider(self):
        with transaction.atomic(), patch("support.services.EmailMessage.send") as send:
            with self.assertRaises(RuntimeError): self.send()
            send.assert_not_called()

    def test_cleanup_dry_run_apply_and_user_cascade(self):
        row = self.send()
        SupportSubmission.objects.filter(pk=row.pk).update(started_at=timezone.now()-timedelta(days=9),
            lease_expires_at=timezone.now()-timedelta(days=8), expires_at=timezone.now()-timedelta(days=1))
        out = io.StringIO(); call_command("purge_support_submissions", "--dry-run", stdout=out)
        self.assertTrue(SupportSubmission.objects.exists())
        call_command("purge_support_submissions", "--apply", stdout=out); self.assertFalse(SupportSubmission.objects.exists())
        self.send(); self.user.delete(); self.assertFalse(SupportSubmission.objects.exists())
