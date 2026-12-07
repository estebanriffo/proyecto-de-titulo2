from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.db import close_old_connections, connection, transaction
from django.test import override_settings

from accounts.models import User
from activities.models import Activity
from activities.tests import cover_image
from adaptations.models import ActivityAdaptation, REVIEW_KEYS
from adaptations.services.publishing import prepare_publication, publish_adaptation
from .content_fixtures import activity_content
from .test_source_transactions import SourceTransactionFixture
from .test_adaptable_packages import PackageFixture


class PublicationTransactionTests(PackageFixture, SourceTransactionFixture):
    def setUp(self):
        super().setUp()
        self.prepare_registry()
        self.owner.groups.add(Group.objects.get_or_create(name="docente")[0])
        self.student = User.objects.create_user("destinatario.ficticio@aprendo.example")
        self.student.groups.add(Group.objects.get_or_create(name="estudiante")[0])
        for user in (self.owner, self.student):
            EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        self.original = self.source()
        self.draft = ActivityAdaptation.objects.create(owner=self.owner, source=self.original, activity_type="clasificar",
            content=activity_content(), status="draft", learning_objective=activity_content()["learning_objective"], educational_level="Básico", template_version="1.0.0")
        config = override_settings(GODOT_ACTIVITIES_ROOT=self.root / "published")
        config.enable(); self.addCleanup(config.disable)

    def prepare(self):
        self.draft = prepare_publication(user=self.owner, adaptation_id=self.draft.pk, revision=self.draft.revision,
            student_ids=[self.student.pk], cover=cover_image())

    def test_dos_publicaciones_concurrentes_producen_la_misma_copia(self):
        self.prepare()
        barrier = Barrier(2, timeout=15)
        def publish(_):
            close_old_connections()
            try:
                barrier.wait()
                return publish_adaptation(user=self.owner, adaptation_id=self.draft.pk, revision=self.draft.revision, checks=dict.fromkeys(REVIEW_KEYS, True)).pk
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as executor:
            ids = list(executor.map(publish, range(2)))
        self.assertEqual(ids[0], ids[1])
        self.assertEqual(Activity.objects.count(), 1)
        self.assertEqual(len(list((self.root / "published").iterdir())), 1)

    def test_preparacion_rechaza_atomic_externo_sin_archivos_huerfanos(self):
        with transaction.atomic(), self.assertRaises(RuntimeError): self.prepare()
        self.assertFalse((self.root / "covers").exists())
        self.assertFalse(Activity.objects.exists())

    def test_publicacion_rechaza_atomic_externo_sin_activar_la_copia(self):
        self.prepare()
        with transaction.atomic(), self.assertRaises(RuntimeError):
            publish_adaptation(user=self.owner, adaptation_id=self.draft.pk, revision=self.draft.revision, checks=dict.fromkeys(REVIEW_KEYS, True))
        self.assertFalse(Activity.objects.get().is_active)
