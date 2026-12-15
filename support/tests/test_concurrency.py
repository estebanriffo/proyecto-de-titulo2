from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.db import close_old_connections, connection
from django.test import TransactionTestCase, override_settings

from accounts.models import User
from support.models import SupportSubmission
from support.services import issue_token, send_support


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", SUPPORT_TO_EMAIL="company@example.test",
    DEFAULT_FROM_EMAIL="support@example.test", SUPPORT_REQUESTS_PER_HOUR=3, SUPPORT_REQUESTS_PER_DAY=10)
class ConcurrencyTests(TransactionTestCase):
    def test_concurrent_same_key_sends_once_and_does_not_hold_database_transaction(self):
        user = User.objects.create_user("concurrency@support.example", "Ficticia!2026")
        user.groups.add(Group.objects.get_or_create(name="estudiante")[0])
        EmailAddress.objects.create(user=user, email=user.email, verified=True, primary=True)
        token = issue_token(user); started, release = Event(), Event()

        def provider(*args, **kwargs):
            self.assertFalse(connection.in_atomic_block)
            started.set()
            if not release.wait(15): raise RuntimeError("El segundo envío no terminó a tiempo")
            return 1

        def attempt():
            close_old_connections()
            try:
                return send_support(user=user, token=token, category="technical", message="Prueba ficticia concurrente.").status
            finally:
                connection.close()

        with patch("support.services.EmailMessage.send", side_effect=provider) as transport, ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(attempt)
            try:
                self.assertTrue(started.wait(15))
                second = pool.submit(attempt)
                self.assertEqual(second.result(timeout=15), "processing")
            finally:
                release.set()
            self.assertEqual(first.result(timeout=15), "accepted")
            transport.assert_called_once()
        self.assertEqual(SupportSubmission.objects.count(), 1)
