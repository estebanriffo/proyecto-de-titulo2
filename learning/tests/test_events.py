from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models.signals import post_save
from django.http import Http404
from django.utils import timezone

from accounts.models import User
from adaptations.models import ActivityAdaptation
from adaptations.schemas import SUPPORT_KEYS
from learning.models import StudentActivityRun, StudentInteractionEvent
from learning.services import record_interaction_event

from .fixtures import RunFixture


class EventFixture(RunFixture):
    def setUp(self):
        super().setUp()
        self.run, _ = self.start()
        self.unit_key = self.run.unit_manifest[0]["unit_key"]

    def answer(self, **overrides):
        data = {"run": self.run, "unit_key": self.unit_key, "kind": "answer", "is_correct": False}
        data.update(overrides)
        return StudentInteractionEvent.objects.create(**data)

    def record(self, **overrides):
        data = {
            "request": self.request(), "run_id": self.run.pk, "event_id": uuid4(),
            "unit_key": self.unit_key, "kind": "answer", "evaluated_correctness": False,
        }
        data.update(overrides)
        return record_interaction_event(**data)

    def enable_hints(self):
        self.activity, self.adaptation = self.publication(
            supports={**dict.fromkeys(SUPPORT_KEYS, False), "graded_hints": True},
            hints=["Primera pista.", "Segunda pista.", "Tercera pista."],
        )
        self.run, _ = self.start()
        self.unit_key = self.run.unit_manifest[0]["unit_key"]


class StudentEventModelTests(EventFixture):
    def test_registra_resultado_sin_seleccion_ni_contadores_del_navegador(self):
        event = self.answer()
        event.refresh_from_db()
        self.run.refresh_from_db()
        self.assertIs(event.is_correct, False)
        self.assertIsNone(event.hint_index)
        self.assertEqual(event.sequence, 1)
        self.assertEqual(self.run.last_event_sequence, 1)
        self.assertEqual({field.name for field in event._meta.concrete_fields}, {
            "id", "run", "unit_key", "kind", "is_correct", "hint_index", "sequence", "created_at",
        })

    def test_respuestas_correctas_e_incorrectas_conservan_orden_y_hora_del_servidor(self):
        future = timezone.now() + timedelta(days=365)
        first = self.answer(is_correct=True, created_at=future)
        second = self.answer()
        self.assertEqual(list(self.run.events.values_list("sequence", flat=True)), [1, 2])
        self.assertLess(first.created_at, future)
        self.assertGreaterEqual(first.created_at, self.run.created_at)
        self.assertGreaterEqual(second.created_at, first.created_at)
        self.run.refresh_from_db()
        self.assertEqual(self.run.last_event_sequence, 2)

    def test_combinaciones_y_tipos_invalidos_no_crean_eventos(self):
        for values in (
            {"is_correct": None}, {"is_correct": "True"}, {"is_correct": 1},
            {"hint_index": 0}, {"kind": "otro"},
            {"kind": "hint", "is_correct": True, "hint_index": 0},
            {"kind": "hint", "is_correct": None, "hint_index": None},
            {"kind": "hint", "is_correct": None, "hint_index": -1},
            {"kind": "hint", "is_correct": None, "hint_index": 3},
            {"kind": "hint", "is_correct": None, "hint_index": False},
            {"kind": "hint", "is_correct": None, "hint_index": "0"},
        ):
            with self.subTest(fields=values), self.assertRaises(ValidationError):
                self.answer(**values)
        self.assertFalse(StudentInteractionEvent.objects.exists())
        self.run.refresh_from_db()
        self.assertEqual(self.run.last_event_sequence, 0)

    def test_pistas_solo_si_estan_habilitadas_y_existen_en_la_unidad(self):
        with self.assertRaises(ValidationError):
            self.answer(kind="hint", is_correct=None, hint_index=0)
        self.enable_hints()
        for index in (0, 1, 2):
            event = self.answer(kind="hint", is_correct=None, hint_index=index)
            self.assertEqual(event.hint_index, index)
            self.assertIsNone(event.is_correct)
        self.run.refresh_from_db()
        self.assertEqual(self.run.last_event_sequence, 3)

    def test_pista_dentro_del_limite_global_pero_ausente_en_el_manifiesto_se_rechaza(self):
        self.activity, self.adaptation = self.publication(
            supports={**dict.fromkeys(SUPPORT_KEYS, False), "graded_hints": True},
        )
        self.run, _ = self.start()
        self.unit_key = self.run.unit_manifest[0]["unit_key"]
        with self.assertRaises(ValidationError):
            self.answer(kind="hint", is_correct=None, hint_index=1)

    def test_unidad_ajena_ejecucion_inexistente_y_secuencias_forjadas(self):
        for values in ({"unit_key": "otra-unidad"}, {"run_id": uuid4()},
                       {"sequence": 0}, {"sequence": 2}, {"sequence": True}, {"sequence": "1"}):
            with self.subTest(fields=values), self.assertRaises(ValidationError):
                self.answer(**values)
        self.assertEqual(self.answer().sequence, 1)

    def test_restricciones_de_payload_y_orden_en_postgresql(self):
        event = self.answer()
        for values in (
            {"is_correct": None}, {"hint_index": 0}, {"kind": "otro"},
            {"kind": "hint", "is_correct": False, "hint_index": 0},
            {"kind": "hint", "is_correct": None, "hint_index": None},
            {"kind": "hint", "is_correct": None, "hint_index": 3}, {"sequence": 0},
        ):
            with self.subTest(fields=values), self.assertRaises(IntegrityError), transaction.atomic():
                StudentInteractionEvent.objects.filter(pk=event.pk).update(**values)
        duplicate = deepcopy(event)
        duplicate.pk = uuid4()
        with self.assertRaises(IntegrityError), transaction.atomic():
            StudentInteractionEvent.objects.bulk_create([duplicate])
        duplicate.pk, duplicate.sequence = event.pk, 2
        with self.assertRaises(IntegrityError), transaction.atomic():
            StudentInteractionEvent.objects.bulk_create([duplicate])

    def test_evento_no_se_puede_editar_ni_borrar_individualmente(self):
        event = self.answer()
        event.is_correct = True
        with self.assertRaises(ValidationError) as error:
            event.save()
        self.assertEqual(error.exception.code, "event_immutable")
        with self.assertRaises(ValidationError):
            event.delete()
        event.refresh_from_db()
        self.assertIs(event.is_correct, False)

    def test_ejecuciones_cerradas_o_vencidas_no_aceptan_eventos_nuevos(self):
        self.run.status, self.run.completed_at = "completed", timezone.now()
        self.run.save(update_fields=["status", "completed_at"])
        with self.assertRaises(ValidationError) as error:
            self.answer()
        self.assertEqual(error.exception.code, "run_closed")
        self.run, _ = self.start()
        with patch("learning.models.timezone.now", return_value=self.run.expires_at):
            with self.assertRaises(ValidationError) as error:
                self.answer()
            self.assertEqual(error.exception.code, "run_expired")

    def test_borrar_ejecucion_o_estudiante_elimina_eventos_en_cascada(self):
        event = self.answer()
        self.run.delete()
        self.assertFalse(StudentInteractionEvent.objects.filter(pk=event.pk).exists())
        self.run, _ = self.start()
        self.answer()
        self.student.delete()
        self.assertFalse(StudentInteractionEvent.objects.exists())

    def test_fallo_al_guardar_cursor_revierte_tambien_el_evento(self):
        def fail_cursor(sender, instance, **kwargs):
            if instance.pk == self.run.pk and instance.last_event_sequence:
                raise RuntimeError("Fallo ficticio de persistencia del cursor")

        post_save.connect(fail_cursor, sender=StudentActivityRun, weak=False)
        try:
            with self.assertRaises(RuntimeError):
                self.answer()
        finally:
            post_save.disconnect(fail_cursor, sender=StudentActivityRun)
        self.assertFalse(StudentInteractionEvent.objects.exists())
        self.run.refresh_from_db()
        self.assertEqual(self.run.last_event_sequence, 0)
        self.assertEqual(self.answer().sequence, 1)


class StudentEventServiceTests(EventFixture):
    def test_reenvio_uuid_devuelve_resultado_original_sin_incrementar_cursor(self):
        event, created = self.record()
        replay, replay_created = self.record(event_id=event.pk, evaluated_correctness=True)
        self.assertTrue(created)
        self.assertFalse(replay_created)
        self.assertEqual(event.pk, replay.pk)
        self.assertIs(replay.is_correct, False)
        self.run.refresh_from_db()
        self.assertEqual(self.run.last_event_sequence, 1)
        self.assertEqual(self.run.events.count(), 1)

    def test_reenvio_aceptado_despues_del_cierre_y_evento_nuevo_rechazado(self):
        event, _ = self.record()
        self.run.refresh_from_db()
        self.run.status, self.run.completed_at = "completed", timezone.now()
        self.run.save(update_fields=["status", "completed_at"])
        replay, created = self.record(event_id=event.pk)
        self.assertFalse(created)
        self.assertEqual(replay.pk, event.pk)
        with self.assertRaises(ValidationError) as error:
            self.record()
        self.assertEqual(error.exception.code, "run_closed")

    def test_uuid_no_puede_reutilizarse_para_otra_unidad_tipo_o_ejecucion(self):
        event, _ = self.record()
        for values in (
            {"unit_key": self.run.unit_manifest[1]["unit_key"]},
            {"kind": "hint", "evaluated_correctness": None, "hint_index": 0},
        ):
            with self.subTest(fields=values), self.assertRaises(ValidationError) as error:
                self.record(event_id=event.pk, **values)
            self.assertEqual(error.exception.code, "event_request_conflict")
        activity, _ = self.publication()
        other, _ = self.start(activity_id=activity.pk)
        with self.assertRaises(ValidationError) as error:
            self.record(event_id=event.pk, run_id=other.pk)
        self.assertEqual(error.exception.code, "event_request_conflict")
        other.refresh_from_db()
        self.assertEqual(other.last_event_sequence, 0)

    def test_uuid_de_pista_no_puede_reutilizarse_para_otro_indice(self):
        self.enable_hints()
        event, _ = self.record(kind="hint", evaluated_correctness=None, hint_index=0)
        replay, created = self.record(event_id=event.pk, kind="hint", evaluated_correctness=None, hint_index=0)
        self.assertFalse(created)
        self.assertEqual(replay.pk, event.pk)
        for index in (1, False):
            with self.subTest(index=index), self.assertRaises(ValidationError):
                self.record(event_id=event.pk, kind="hint", evaluated_correctness=None, hint_index=index)

    def test_identidad_resultado_secuencia_y_fechas_no_se_toman_del_cuerpo(self):
        request = self.request(student_id=self.other.pk, is_correct=True, sequence=999,
                               hint_index=1, response="dato ficticio descartado", created_at="2099-01-01")
        event, _ = self.record(request=request, evaluated_correctness=False)
        self.assertIs(event.is_correct, False)
        self.assertEqual(event.sequence, 1)
        self.assertEqual(event.run.student_id, self.student.pk)
        self.assertFalse(hasattr(event, "response"))

    def test_rol_correo_y_cuenta_se_comprueban_en_cada_solicitud(self):
        for user in (AnonymousUser(), self.teacher, self.admin):
            with self.subTest(user=type(user).__name__), self.assertRaises(PermissionDenied):
                self.record(request=self.request(user))
        request = self.request()
        EmailAddress.objects.filter(user=self.student).update(verified=False)
        with self.assertRaises(PermissionDenied):
            self.record(request=request)
        EmailAddress.objects.filter(user=self.student).update(verified=True)
        User.objects.filter(pk=self.student.pk).update(is_active=False)
        with self.assertRaises(PermissionDenied):
            self.record(request=request)

    def test_ejecucion_ajena_inexistente_y_asignacion_revocada_no_revelan_resultados(self):
        event, _ = self.record()
        other = self.user("eventos-otro-estudiante", "estudiante")
        self.activity.students.add(other)
        with self.assertRaises(Http404):
            self.record(request=self.request(other), event_id=event.pk)
        with self.assertRaises(Http404):
            self.record(run_id=uuid4())
        self.activity.students.remove(self.student)
        with self.assertRaises(Http404):
            self.record(event_id=event.pk)

    def test_datos_vencidos_no_se_devuelven_ni_en_reenvios(self):
        event, _ = self.record()
        with patch("learning.models.timezone.now", return_value=self.run.expires_at):
            with self.assertRaises(Http404):
                self.record(event_id=event.pk)

    def test_no_acepta_revision_o_contenido_distintos_del_inicio(self):
        event, _ = self.record()
        content = deepcopy(self.adaptation.content)
        content["items"][0]["prompt"] = "Consigna alterada en la persistencia de prueba."
        ActivityAdaptation.objects.filter(pk=self.adaptation.pk).update(content=content)
        with self.assertRaises(ValidationError) as error:
            self.record(event_id=event.pk)
        self.assertEqual(error.exception.code, "run_content_changed")

    def test_uuid_invalido_no_crea_eventos(self):
        for value in (None, "incorrecto", 17, {}):
            with self.subTest(value=value), self.assertRaises(ValidationError) as error:
                self.record(event_id=value)
            self.assertEqual(error.exception.code, "invalid_event_id")
        self.assertFalse(StudentInteractionEvent.objects.exists())
