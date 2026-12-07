from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from activities.models import Activity
from adaptations.access import visible_adaptations
from adaptations.models import ActivityAdaptation, REVIEW_KEYS, SUPPORT_KEYS

from .content_fixtures import activity_content
from .test_sources import SourceFixture


class AdaptationFixture(SourceFixture):
    def setUp(self):
        super().setUp()
        self.original = self.source()

    def adaptation(self, **overrides):
        data = {
            "owner": self.teacher, "source": self.original, "activity_type": "clasificar",
            "learning_objective": "Reconocer la categoría de los animales.",
            "educational_level": "Primero básico",
            "input_snapshot": deepcopy(self.original.normalized_content),
        }
        data.update(overrides)
        return ActivityAdaptation.objects.create(**data)

    def draft(self, **overrides):
        data = {"status": "draft", "content": activity_content()}
        data.update(overrides)
        return self.adaptation(**data)

    def activity(self, **overrides):
        data = {"owner": self.teacher, "title": "Copia de prueba", "entrypoint": "index.html"}
        data.update(overrides)
        return Activity.objects.create(**data)

    def review(self, adaptation, reviewer=None):
        adaptation.reviewed_revision = adaptation.revision
        adaptation.reviewer = reviewer or self.teacher
        adaptation.reviewed_at = timezone.now()
        adaptation.review_checks = dict.fromkeys(REVIEW_KEYS, True)
        adaptation.save()


@override_settings(GEMINI_ENABLED=False, GEMINI_API_KEY="", GEMINI_MODEL="")
class AdaptationModelTests(AdaptationFixture):
    def test_persistencia_sin_proveedor_con_fuente_original_conservada(self):
        with patch("google.genai.Client", side_effect=AssertionError("No debe llamar al proveedor")):
            adaptation = self.adaptation()
            adaptation.refresh_from_db()
        self.assertEqual(adaptation.status, "generating")
        self.assertEqual(adaptation.revision, 1)
        self.assertEqual(set(adaptation.supports), set(SUPPORT_KEYS))
        self.assertTrue(all(value is False for value in adaptation.supports.values()))
        self.assertIsNone(adaptation.activity_id)
        self.assertEqual(adaptation.input_snapshot, self.original.normalized_content)
        with self.original.original_file.open("rb") as original_file:
            self.assertEqual(original_file.read(), self.content)

    def test_fuente_ajena_se_rechaza_y_administrador_puede_utilizarla(self):
        with self.assertRaises(ValidationError) as error:
            self.adaptation(owner=self.other)
        self.assertIn("source", error.exception.message_dict)
        self.assertEqual(self.adaptation(owner=self.admin).source_id, self.original.pk)
        for user in (self.student,):
            with self.assertRaises(ValidationError):
                self.adaptation(owner=user)

    def test_relaciones_inexistentes_devuelven_errores_de_validacion(self):
        for overrides, field in (({"source_id": uuid4()}, "source"), ({"owner_id": 999999}, "owner"),
                                 ({"parent_id": uuid4()}, "parent"), ({"activity_id": uuid4()}, "activity")):
            with self.subTest(field=field), self.assertRaises(ValidationError) as error:
                self.adaptation(**overrides)
            self.assertIn(field, error.exception.message_dict)

    def test_regeneracion_crea_hija_sin_sustituir_origen(self):
        parent = self.draft()
        child = self.adaptation(parent=parent)
        self.assertNotEqual(child.request_key, parent.request_key)
        self.assertEqual(child.parent_id, parent.pk)
        self.assertEqual(child.source_id, parent.source_id)
        self.assertEqual(ActivityAdaptation.objects.count(), 2)
        with self.assertRaises(ValidationError):
            self.adaptation(owner=self.other, source=self.source(owner=self.other), parent=parent)
        self.assertEqual(self.adaptation(owner=self.admin, parent=parent).parent_id, parent.pk)

    def test_relaciones_protegidas_y_unica_copia_por_adaptacion(self):
        activity = self.activity()
        parent = self.draft(activity=activity)
        self.adaptation(parent=parent)
        for instance in (self.original, activity, parent):
            with self.subTest(model=type(instance).__name__), self.assertRaises(ProtectedError):
                instance.delete()
        with self.assertRaises(ValidationError):
            self.draft(activity=activity)

    def test_copia_pertenece_al_propietario_y_conserva_original(self):
        for activity in (self.activity(owner=self.other), self.activity(is_active=True)):
            with self.subTest(activity=activity.pk), self.assertRaises(ValidationError):
                self.draft(activity=activity)
        original_activity = self.activity()
        source = self.source(source_activity=original_activity)
        with self.assertRaises(ValidationError):
            self.draft(source=source, activity=original_activity)

    def test_seis_apoyos_booleanos_sin_claves_desconocidas(self):
        valid = dict.fromkeys(SUPPORT_KEYS, True)
        invalid = ({}, [], {**valid, "diagnostico": False}, {**valid, SUPPORT_KEYS[0]: 1},
                   {key: value for key, value in valid.items() if key != SUPPORT_KEYS[0]})
        for supports in invalid:
            with self.subTest(supports=supports), self.assertRaises(ValidationError):
                self.adaptation(supports=supports)
        self.assertEqual(self.adaptation(supports=valid).supports, valid)

    def test_textos_obligatorios_longitudes_y_json_acotado(self):
        invalid = (
            {"learning_objective": "   "}, {"educational_level": "\t"},
            {"learning_objective": "a" * 1001}, {"educational_level": "a" * 121},
            {"content": []}, {"content": {"x": float("nan")}},
            {"input_snapshot": {"x": "á" * (128 * 1024)}},
            {"content": {"x": "a" * (256 * 1024)}},
            {"error_code": "mensaje privado con espacios"},
        )
        for values in invalid:
            with self.subTest(fields=tuple(values)), self.assertRaises(ValidationError):
                self.adaptation(**values)

    def test_clave_unica_global_incluso_otro_propietario(self):
        adaptation = self.adaptation()
        with self.assertRaises(ValidationError):
            self.adaptation(owner=self.admin, request_key=adaptation.request_key)
        duplicate = deepcopy(adaptation)
        duplicate.pk = uuid4()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ActivityAdaptation.objects.bulk_create([duplicate])

    def test_restricciones_en_postgresql_no_dependen_del_formulario(self):
        adaptation = self.adaptation()
        for values in (
            {"revision": 0}, {"status": "inexistente"}, {"activity_type": "inexistente"},
            {"parent_id": adaptation.pk}, {"reviewed_revision": 1}, {"status": "published"},
            {"generation_finished_at": timezone.now()},
            {"generation_started_at": timezone.now(), "generation_finished_at": timezone.now() - timedelta(days=1)},
        ):
            with self.subTest(values=tuple(values)), self.assertRaises(IntegrityError), transaction.atomic():
                ActivityAdaptation.objects.filter(pk=adaptation.pk).update(**values)

    def test_identidad_y_copia_vinculada_no_se_pueden_reemplazar(self):
        adaptation = self.draft(activity=self.activity())
        for field, value in (("owner", self.admin), ("source", self.source()),
                             ("parent", self.adaptation()), ("request_key", uuid4()),
                             ("activity", self.activity())):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                setattr(adaptation, field, value)
                adaptation.save()
            adaptation.refresh_from_db()

    def test_estados_de_generacion_y_error_sin_reintento_implicito(self):
        failed = self.adaptation()
        failed.status = "error"
        failed.error_code = "provider_unavailable"
        failed.generation_started_at = timezone.now()
        failed.generation_finished_at = timezone.now()
        failed.save()
        self.assertEqual(failed.revision, 1)
        for status in ("generating", "draft"):
            failed.status = status
            with self.assertRaises(ValidationError):
                failed.save()
        failed.refresh_from_db()
        failed.learning_objective = "Otro objetivo"
        with self.assertRaises(ValidationError):
            failed.save()
        draft = self.adaptation()
        draft.status = "draft"
        draft.content = activity_content()
        draft.save()
        self.assertEqual(draft.revision, 2)
        draft.status = "generating"
        with self.assertRaises(ValidationError):
            draft.save()

    def test_editar_cada_configuracion_incrementa_revision_y_retira_rubrica(self):
        adaptation = self.draft()
        changes = (
            ("learning_objective", "Agrupar seres vivos."), ("educational_level", "Segundo básico"),
            ("supports", dict.fromkeys(SUPPORT_KEYS, True)), ("content", activity_content(title="Seres vivos")),
            ("input_snapshot", {"paragraphs": ["Nuevo texto docente."]}),
            ("activity_type", "relacionar"), ("template_version", "base-v1"),
            ("activity", self.activity()),
        )
        for field, value in changes:
            self.review(adaptation)
            previous_revision = adaptation.revision
            setattr(adaptation, field, value)
            if field == "activity_type":
                adaptation.content = activity_content(value)
            for name in ("activity_type", "learning_objective", "supports"):
                adaptation.content[name] = getattr(adaptation, name)
            adaptation.save()
            adaptation.refresh_from_db()
            with self.subTest(field=field):
                self.assertEqual(adaptation.revision, previous_revision + 1)
                self.assertIsNone(adaptation.reviewed_revision)
                self.assertIsNone(adaptation.reviewer_id)
                self.assertIsNone(adaptation.reviewed_at)
                self.assertEqual(adaptation.review_checks, {})
        self.original.refresh_from_db()
        self.assertEqual(self.original.normalized_content["paragraphs"], ["Clasificar animales."])

    def test_metadatos_no_incrementan_revision_y_guardado_parcial_respeta_campos(self):
        adaptation = self.draft()
        self.review(adaptation)
        adaptation.content["title"] = "Cambio no solicitado"
        adaptation.input_tokens = 21
        adaptation.save(update_fields=["input_tokens"])
        self.assertEqual(adaptation.content["title"], "Animales")
        self.assertEqual(adaptation.input_tokens, 21)
        self.assertEqual(adaptation.revision, 1)
        self.assertEqual(adaptation.reviewed_revision, 1)
        adaptation.content["title"] = "Nuevo contenido"
        adaptation.save(update_fields=["content"])
        self.assertEqual(adaptation.revision, 2)
        self.assertIsNone(adaptation.reviewed_revision)
        with self.assertRaises(ValueError):
            adaptation.save(update_fields=["revision"])

    def test_edicion_obsoleta_se_rechaza_sin_perder_la_primera(self):
        adaptation = self.draft()
        stale = ActivityAdaptation.objects.get(pk=adaptation.pk)
        adaptation.content["title"] = "Cambio guardado"
        adaptation.save()
        stale.content["title"] = "Cambio obsoleto"
        with self.assertRaises(ValidationError) as error:
            stale.save()
        self.assertEqual(error.exception.code, "revision_conflict")
        adaptation.refresh_from_db()
        self.assertEqual(adaptation.content["title"], "Cambio guardado")

    def test_rubrica_completa_revision_actual_y_revisor_autorizado(self):
        adaptation = self.draft()
        for reviewer, checks, revision in (
            (self.teacher, dict.fromkeys(REVIEW_KEYS[:3], True), 1),
            (self.teacher, {**dict.fromkeys(REVIEW_KEYS, True), "supports": False}, 1),
            (self.teacher, dict.fromkeys(REVIEW_KEYS, True), 2),
            (self.other, dict.fromkeys(REVIEW_KEYS, True), 1),
            (self.student, dict.fromkeys(REVIEW_KEYS, True), 1),
        ):
            adaptation.reviewer = reviewer
            adaptation.reviewed_at = timezone.now()
            adaptation.reviewed_revision = revision
            adaptation.review_checks = checks
            with self.subTest(reviewer=reviewer.pk, revision=revision), self.assertRaises(ValidationError):
                adaptation.save()
            adaptation.refresh_from_db()
        self.review(adaptation, self.admin)
        with self.assertRaises(ProtectedError):
            self.admin.delete()

    def test_publicacion_exige_revision_previa_y_queda_inmutable(self):
        adaptation = self.draft(activity=self.activity(), template_version="base-v1")
        adaptation.status = "published"
        with self.assertRaises(ValidationError):
            adaptation.save()
        adaptation.status = "draft"
        self.review(adaptation)
        adaptation.content["title"] = "Cambio sin revisar"
        adaptation.status = "published"
        with self.assertRaises(ValidationError):
            adaptation.save()
        adaptation.refresh_from_db()
        adaptation.status = "published"
        adaptation.save()
        adaptation.content["title"] = "Cambio sobre publicación"
        with self.assertRaises(ValidationError) as error:
            adaptation.save()
        self.assertEqual(error.exception.code, "published_immutable")

    def test_propietario_sin_rol_no_puede_seguir_guardando(self):
        adaptation = self.draft()
        self.teacher.groups.clear()
        adaptation.content["title"] = "Intento tras revocación"
        with self.assertRaises(ValidationError):
            adaptation.save()

    def test_desactivacion_del_propietario_se_comprueba_sin_reutilizar_cache(self):
        adaptation = self.draft()
        type(self.teacher).objects.filter(pk=self.teacher.pk).update(is_active=False)
        adaptation.content["title"] = "Intento con cuenta desactivada"
        with self.assertRaises(ValidationError):
            adaptation.save()

    def test_consultas_por_propietario_y_administrador_con_revocacion(self):
        adaptation = self.draft()
        self.assertEqual(list(visible_adaptations(self.teacher)), [adaptation])
        self.assertEqual(list(visible_adaptations(self.admin)), [adaptation])
        for user in (self.other, self.student, AnonymousUser()):
            self.assertFalse(visible_adaptations(user).exists())
        self.teacher.groups.clear()
        self.assertFalse(visible_adaptations(self.teacher).exists())

    def test_ruta_antigua_no_publica_copias_adaptadas(self):
        activity = self.activity()
        draft = self.draft(activity=activity)
        self.client.force_login(self.teacher)
        url = reverse("activities:play", args=[activity.pk])
        response = self.client.get(url)
        self.assertRedirects(response, reverse("adaptations:draft_preview", args=[draft.pk]), fetch_redirect_response=False)
        response = self.client.post(url, dict.fromkeys(REVIEW_KEYS, "on"))
        self.assertEqual(response.status_code, 403)
        activity.refresh_from_db()
        self.assertFalse(activity.is_active)


class AdaptationContentValidationTests(AdaptationFixture):
    def test_borradores_de_las_cuatro_variantes_se_guardan_validados(self):
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            content = activity_content(kind)
            adaptation = self.draft(activity_type=kind, content=content)
            adaptation.refresh_from_db()
            with self.subTest(kind=kind):
                self.assertEqual(adaptation.content, content)

    def test_un_borrador_no_admite_contenido_vacio_o_solo_portada(self):
        for content in ({}, {"title": "Portada sin preguntas"}):
            with self.subTest(content=content), self.assertRaises(ValidationError) as error:
                self.draft(content=content)
            self.assertIn("content", error.exception.message_dict)
        self.assertFalse(ActivityAdaptation.objects.exists())

    def test_no_se_puede_guardar_propuesta_que_cambie_decisiones_docentes(self):
        for content in (
            activity_content("elegir"), activity_content(learning_objective="Otro objetivo."),
            activity_content(supports={**dict.fromkeys(SUPPORT_KEYS, False), "brief_instructions": True}),
        ):
            with self.subTest(kind=content["activity_type"]), self.assertRaises(ValidationError) as error:
                self.draft(content=content)
            self.assertIn("content", error.exception.message_dict)

    def test_edicion_invalida_no_cambia_contenido_revision_ni_rubrica_persistidos(self):
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            with self.subTest(kind=kind):
                adaptation = self.draft(activity_type=kind, content=activity_content(kind))
                self.review(adaptation)
                original = deepcopy(adaptation.content)
                item = adaptation.content["items"][0]
                if kind == "relacionar":
                    item["solution_pairs"][0]["right_id"] = "ajeno"
                elif kind == "clasificar":
                    item["solution_categories"][0]["category_id"] = "ajena"
                elif kind == "elegir":
                    item["correct_option_id"] = "ajena"
                else:
                    item["correct_order"] = ["paso_1", "paso_1", "paso_3"]
                with self.assertRaises(ValidationError):
                    adaptation.save(update_fields=["content"])
                adaptation.refresh_from_db()
                self.assertEqual(adaptation.content, original)
                self.assertEqual(adaptation.revision, 1)
                self.assertEqual(adaptation.reviewed_revision, 1)
                self.assertEqual(adaptation.review_checks, dict.fromkeys(REVIEW_KEYS, True))

    def test_generacion_y_error_admiten_ausencia_de_propuesta_pero_no_datos_invalidos(self):
        for status in ("generating", "error"):
            adaptation = self.adaptation(status=status)
            self.assertEqual(adaptation.content, {})
            with self.assertRaises(ValidationError):
                self.adaptation(status=status, content={"script": "dato ficticio"})

    def test_se_persiste_contenido_normalizado_sin_alterar_el_objeto_recibido(self):
        content = activity_content(title="  Matema\u0301ticas  ")
        adaptation = self.draft(content=content)
        adaptation.refresh_from_db()
        self.assertEqual(adaptation.content["title"], "Matemáticas")
        self.assertEqual(content["title"], "  Matema\u0301ticas  ")
