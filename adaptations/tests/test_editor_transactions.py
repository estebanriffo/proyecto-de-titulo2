import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Barrier

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.db import close_old_connections, connection, transaction
from django.test import Client, override_settings
from django.urls import reverse

from adaptations.models import ActivityAdaptation
from adaptations.services.editing import save_draft
from .content_fixtures import activity_content
from .test_source_transactions import SourceTransactionFixture


@override_settings(SECURE_SSL_REDIRECT=False)
class EditorTransactionTests(SourceTransactionFixture):
    def setUp(self):
        super().setUp()
        self.owner.groups.add(Group.objects.get_or_create(name="docente")[0])
        EmailAddress.objects.create(user=self.owner, email=self.owner.email, primary=True, verified=True)
        self.original = self.source()
        self.draft = ActivityAdaptation.objects.create(owner=self.owner, source=self.original, status="draft",
            activity_type="clasificar", learning_objective=activity_content()["learning_objective"],
            educational_level="Primero básico", content=activity_content())

    def test_dos_post_concurrentes_guardan_una_revision_y_el_otro_recibe_conflicto(self):
        barrier = Barrier(2, timeout=15)
        url = reverse("adaptations:state", args=[self.draft.pk])
        def save(title):
            close_old_connections()
            try:
                client = Client()
                client.force_login(self.owner)
                content = deepcopy(self.draft.content)
                content["title"] = title
                barrier.wait()
                response = client.post(url, json.dumps({"revision": 1, "content": content, "educational_level": "Primero básico"}), content_type="application/json")
                return response.status_code, title
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(save, ["Primer cambio", "Segundo cambio"]))
        self.assertCountEqual([code for code, _ in results], [200, 409])
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.revision, 2)
        self.assertEqual(self.draft.content["title"], next(title for code, title in results if code == 200))

    def test_error_externo_revierte_contenido_y_revision(self):
        changed = deepcopy(self.draft.content)
        changed["title"] = "Cambio revertido"
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                save_draft(user=self.owner, adaptation_id=self.draft.pk, revision=1, content=changed, educational_level="Segundo básico")
                raise RuntimeError("Fallo ficticio")
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.revision, 1)
        self.assertEqual(self.draft.content, activity_content())
        self.assertEqual(self.draft.educational_level, "Primero básico")
