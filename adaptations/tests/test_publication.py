from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from django.core.exceptions import ValidationError, PermissionDenied
from django.core.files.base import ContentFile
from django.test import Client, override_settings
from django.urls import reverse

from activities.models import Activity
from activities.tests import cover_image
from adaptations.models import ActivityAdaptation, REVIEW_KEYS
from adaptations.services.publishing import prepare_publication, publish_adaptation
from .test_adaptations import AdaptationFixture
from .test_adaptable_packages import PackageFixture


class PublicationTests(PackageFixture, AdaptationFixture):
    def test_portada_preparada_se_ve_antes_de_publicar_y_conserva_permisos(self):
        self.prepare()
        url = reverse("activities:cover", args=[self.proposal.activity_id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertTrue(b"".join(response.streaming_content).startswith(b"\x89PNG"))
        for user in (self.student, self.other):
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_publicacion_no_duplica_ids_entre_preparacion_y_revision(self):
        from accounts.tests.test_accessibility import Markup
        self.prepare()
        response = self.client.get(reverse("adaptations:publish", args=[self.proposal.pk]))
        self.assertEqual(response.status_code, 200)
        ids = [attrs["id"] for _, attrs in Markup(response.content.decode()).nodes if "id" in attrs]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertContains(response, 'id="review_revision"')

    def test_audio_personalizado_de_copia_publicada_conserva_hashes_y_permisos(self):
        from django.core import signing
        from activities.views import TOKEN_SALT
        self.prepare()
        activity = self.publish()
        token = signing.dumps({"activity": str(activity.pk), "user": self.student.pk}, salt=TOKEN_SALT)
        url = reverse("activities:asset", kwargs={"token": token, "filename": "index.html"})
        bridge_url = reverse("activities:asset", kwargs={"token": token, "filename": "__aamr_audio_bridge.js"})
        response = self.client.get(url)
        self.assertContains(response, "__aamr_audio_bridge.js")
        self.assertNotIn("allow-same-origin", response["Content-Security-Policy"])
        bridge = self.client.get(bridge_url)
        self.assertEqual(bridge.status_code, 200)
        self.assertIn(b"aamr:set-volume", b"".join(bridge.streaming_content))
        package = self.root / "published" / str(activity.pk) / "package"
        for name, content in self.files.items():
            self.assertEqual((package / name).read_bytes(), content)
        activity.students.clear()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(bridge_url).status_code, 404)

    def setUp(self):
        super().setUp()
        self.prepare_registry()
        self.files_settings = override_settings(GODOT_ACTIVITIES_ROOT=self.root / "published")
        self.files_settings.enable()
        self.addCleanup(self.files_settings.disable)
        self.proposal = self.draft(template_version="1.0.0")
        self.client.force_login(self.teacher)

    def prepare(self, **changes):
        kwargs = dict(user=self.teacher, adaptation_id=self.proposal.pk, revision=self.proposal.revision,
            student_ids=[self.student.pk], cover=cover_image())
        kwargs.update(changes)
        self.proposal = prepare_publication(**kwargs)
        return self.proposal

    def publish(self, **changes):
        kwargs = dict(user=self.teacher, adaptation_id=self.proposal.pk, revision=self.proposal.revision,
            checks=dict.fromkeys(REVIEW_KEYS, True))
        kwargs.update(changes)
        return publish_adaptation(**kwargs)

    def test_preparacion_versionada_copia_inactiva_publicacion_conserva_id_y_original(self):
        self.prepare()
        activity_id = self.proposal.activity_id
        self.assertEqual(self.proposal.revision, 2)
        self.assertFalse(self.proposal.activity.is_active)
        self.assertFalse(self.proposal.activity.students.exists())
        activity = self.publish()
        self.assertEqual(activity.pk, activity_id)
        self.assertTrue(activity.is_active)
        self.assertEqual(list(activity.students.all()), [self.student])
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, "published")
        self.assertEqual(self.proposal.reviewed_revision, self.proposal.revision)
        directory = self.root / "published" / str(activity.pk)
        for name, content in self.files.items():
            self.assertEqual((directory / "package" / name).read_bytes(), content)
        self.assertFalse((directory / "package/aprendo/content.json").exists())
        self.assertEqual(self.publish().pk, activity.pk)
        self.assertEqual(Activity.objects.count(), 1)
        with self.original.original_file.open("rb") as original:
            self.assertEqual(original.read(), self.content)

    def test_sin_configuracion_rubrica_incompleta_o_revision_obsoleta_no_publica(self):
        with self.assertRaises(ValidationError): self.publish()
        self.prepare()
        for changes in ({"checks": {"clarity": True}}, {"revision": 1}, {"checks": dict.fromkeys(REVIEW_KEYS, False)}):
            with self.subTest(changes=changes), self.assertRaises(ValidationError): self.publish(**changes)
        self.assertFalse(Activity.objects.get(pk=self.proposal.activity_id).is_active)

    def test_visual_publication_requires_six_checks_and_compatible_template(self):
        import json
        from adaptations.models import review_keys
        content=deepcopy(self.proposal.content);content['schema_version']=2
        content['items'][0]['visual']={'kind':'tokens','count':3,'description':'Fichas para observar.'}
        self.proposal.content=content;self.proposal.save();self.prepare()
        checks=dict.fromkeys(review_keys(content),True)
        with self.assertRaises(ValidationError):self.publish(checks=checks)
        path=self.registry_root/'registry.json';registry=json.loads(path.read_text())
        for versions in registry['templates'].values():versions['1.0.0']['visual_protocol']=1
        path.write_text(json.dumps(registry))
        for missing in ('visual_fidelity','visual_accessibility'):
            with self.subTest(missing=missing),self.assertRaises(ValidationError):self.publish(checks={**checks,missing:False})
        activity=self.publish(checks=checks)
        self.assertTrue(activity.is_active)
        self.proposal.refresh_from_db();self.assertEqual(self.proposal.review_checks,checks)

    def test_portada_y_destinatarios_modificados_invalidan_revision_y_correos_no_verificados(self):
        self.prepare()
        self.review(self.proposal)
        other = self.user("estudiante-publicacion", "estudiante")
        self.prepare(student_ids=[other.pk], cover=None)
        self.assertEqual(self.proposal.revision, 3)
        self.assertIsNone(self.proposal.reviewed_revision)
        self.assertEqual(self.proposal.publication_settings["student_ids"], [other.pk])
        from allauth.account.models import EmailAddress
        EmailAddress.objects.filter(user=other).update(verified=False)
        with self.assertRaises(ValidationError): self.publish()

    def test_noop_de_configuracion_conserva_revision_y_rubrica(self):
        self.prepare()
        self.review(self.proposal)
        self.prepare(cover=None)
        self.assertEqual(self.proposal.revision, 2)
        self.assertEqual(self.proposal.reviewed_revision, 2)

    def test_portada_invalida_y_destinatario_incompatible_no_crean_archivos_ni_copia(self):
        for changes in ({"cover": ContentFile(b"MZ-no-image", name="cover.png")}, {"student_ids": [self.other.pk]}):
            with self.subTest(changes=changes), self.assertRaises(ValidationError): self.prepare(**changes)
        self.assertFalse(Activity.objects.exists())
        self.assertFalse((self.root / "covers").exists())

    def test_fallo_de_copia_revierte_publicacion_y_elimina_artefactos(self):
        self.prepare()
        with patch("adaptations.services.publishing.shutil.copyfile", side_effect=OSError("fallo ficticio")), self.assertRaises(OSError):
            self.publish()
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, "draft")
        self.assertIsNone(self.proposal.reviewed_revision)
        self.assertFalse(self.proposal.activity.is_active)
        self.assertEqual(list((self.root / "published").iterdir()), [])

    def test_error_despues_de_instalar_revierte_db_y_limpia_copia(self):
        self.prepare()
        from django.db import transaction
        real_atomic = transaction.atomic
        class FailingCommit:
            def __enter__(inner):
                inner.atomic = real_atomic(durable=True)
                return inner.atomic.__enter__()
            def __exit__(inner, exc_type, exc, traceback):
                failure = RuntimeError("Fallo ficticio antes de confirmar")
                inner.atomic.__exit__(RuntimeError, failure, None)
                raise failure
        # El fallo se inyecta en el límite duradero, no en cada transacción interna del modelo.
        def atomic(*args, **kwargs):
            return FailingCommit() if kwargs.get("durable") else real_atomic(*args, **kwargs)
        with patch("adaptations.services.publishing.transaction.atomic", side_effect=atomic), self.assertRaises(RuntimeError):
            self.publish()
        self.assertFalse((self.root / "published" / str(self.proposal.activity_id)).exists())
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, "draft")

    def test_formulario_csrf_portada_privada_ruta_antigua_no_elude_rubrica(self):
        url = reverse("adaptations:publish", args=[self.proposal.pk])
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.teacher)
        self.assertEqual(csrf.post(url, {"action": "prepare"}).status_code, 403)
        response = self.client.post(url, {"action": "prepare", "revision": 1, "students": [self.student.pk], "image": cover_image()})
        self.assertEqual(response.status_code, 302)
        self.proposal.refresh_from_db()
        cover = self.client.get(reverse("adaptations:draft_cover", args=[self.proposal.pk]))
        self.assertEqual(cover.status_code, 200)
        b"".join(cover.streaming_content)
        legacy = reverse("activities:play", args=[self.proposal.activity_id])
        self.assertEqual(self.client.post(legacy, dict.fromkeys(REVIEW_KEYS, True)).status_code, 403)
        self.assertEqual(self.client.post(legacy, {"revision": 1, **dict.fromkeys(REVIEW_KEYS, True)}).status_code, 409)
        response = self.client.post(legacy, {"revision": self.proposal.revision, **dict.fromkeys(REVIEW_KEYS, True)})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Activity.objects.get(pk=self.proposal.activity_id).is_active)

    def test_otro_docente_y_estudiante_no_publican_ni_ven_portada(self):
        self.prepare()
        for user, status in ((self.other, 404), (self.student, 403)):
            self.client.force_login(user)
            for name in ("publish", "draft_cover"):
                self.assertEqual(self.client.get(reverse(f"adaptations:{name}", args=[self.proposal.pk])).status_code, status)
        with self.assertRaises(PermissionDenied): self.publish(user=self.student)
