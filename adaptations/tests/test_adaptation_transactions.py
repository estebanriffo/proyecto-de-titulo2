from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import IntegrityError, close_old_connections, connection, transaction
from django.test import Client, override_settings
from django.urls import reverse

from activities.models import Activity
from adaptations.models import ActivityAdaptation

from .content_fixtures import activity_content
from .test_source_transactions import SourceTransactionFixture


@override_settings(SECURE_SSL_REDIRECT=False)
class AdaptationTransactionTests(SourceTransactionFixture):
    def setUp(self):
        super().setUp()
        self.owner.groups.add(Group.objects.get_or_create(name="docente")[0])
        EmailAddress.objects.create(user=self.owner, email=self.owner.email, primary=True, verified=True)
        self.original = self.source()

    def values(self):
        return {
            "owner_id": self.owner.pk, "source_id": self.original.pk,
            "activity_type": "clasificar", "learning_objective": "Clasificar animales.",
            "educational_level": "Primero básico", "status": "draft",
            "content": activity_content(learning_objective="Clasificar animales."),
        }

    def test_solicitudes_concurrentes_con_misma_clave_crean_una_sola_adaptacion(self):
        request_key = uuid4()
        barrier = Barrier(2, timeout=15)

        def create():
            close_old_connections()
            try:
                barrier.wait()
                try:
                    ActivityAdaptation.objects.create(**self.values(), request_key=request_key)
                except (ValidationError, IntegrityError):
                    return "duplicate"
                return "created"
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: create(), range(2)))
        self.assertCountEqual(results, ["created", "duplicate"])
        self.assertEqual(ActivityAdaptation.objects.filter(request_key=request_key).count(), 1)

    def test_ediciones_concurrentes_aceptan_una_revision_y_rechazan_la_obsoleta(self):
        adaptation = ActivityAdaptation.objects.create(**self.values())
        barrier = Barrier(2, timeout=15)

        def edit(title):
            close_old_connections()
            try:
                copy = ActivityAdaptation.objects.get(pk=adaptation.pk)
                barrier.wait()
                copy.content["title"] = title
                try:
                    copy.save(update_fields=["content"])
                except ValidationError as error:
                    return error.code
                return "saved"
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(edit, ["Animales domésticos", "Animales silvestres"]))
        self.assertCountEqual(results, ["saved", "revision_conflict"])
        adaptation.refresh_from_db()
        self.assertEqual(adaptation.revision, 2)
        self.assertIn(adaptation.content["title"], ["Animales domésticos", "Animales silvestres"])

    def test_rollback_no_guarda_cambios_ni_modifica_fuente(self):
        adaptation = ActivityAdaptation.objects.create(**self.values())
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                adaptation.content["title"] = "Cambio revertido"
                adaptation.save()
                raise RuntimeError("Fallo técnico ficticio")
        connection.close()
        adaptation.refresh_from_db()
        self.assertEqual(adaptation.revision, 1)
        self.assertEqual(adaptation.content["title"], "Animales")
        self.assertTrue(self.original.original_file.storage.exists(self.original.original_file.name))

    def test_publicacion_antigua_y_enlace_simultaneo_no_activan_una_adaptacion_sin_revisar(self):
        activity = Activity.objects.create(owner=self.owner, title="Copia ficticia", entrypoint="index.html")
        barrier = Barrier(2, timeout=15)

        def link():
            close_old_connections()
            try:
                barrier.wait()
                try:
                    ActivityAdaptation.objects.create(**self.values(), activity_id=activity.pk)
                except ValidationError:
                    return "link_rejected"
                return "linked"
            finally:
                connection.close()

        def publish():
            close_old_connections()
            try:
                client = Client()
                client.force_login(self.owner)
                barrier.wait()
                response = client.post(reverse("activities:play", args=[activity.pk]), {
                    "clarity": "on", "suitability": "on", "distractions": "on",
                })
                return response.status_code
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            linked = executor.submit(link)
            published = executor.submit(publish)
            outcome = (linked.result(), published.result())
        self.assertIn(outcome, [("linked", 403), ("link_rejected", 302)])
        activity.refresh_from_db()
        self.assertFalse(activity.is_active and ActivityAdaptation.objects.filter(activity=activity).exists())
