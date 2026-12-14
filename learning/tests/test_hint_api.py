import json
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from django.test import Client, override_settings
from django.urls import reverse

from learning.models import StudentActivityRun
from learning.services import finish_run
from .fixtures import RunFixture


@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False)
class HintApiTests(RunFixture):
    def setUp(self):
        super().setUp()
        self.activity, self.adaptation = self.publication(
            supports={**self.adaptation.supports, "graded_hints": True},
            hints=["Observa el ejemplo.", "Busca qué tienen en común.", "Revisa una característica."],
        )
        self.run, _ = self.start()
        self.client.force_login(self.student)

    def post(self, name, **payload):
        return self.client.post(reverse(f"activities:{name}", args=[self.activity.pk]),
            json.dumps({"run_id": str(self.run.pk), "event_id": str(uuid4()), **payload}),
            content_type="application/json")

    def answer(self, **overrides):
        return self.post("attempt", item_id="ejercicio_1", element_id="oveja",
            **{"selection": "frutas", **overrides})

    def hint(self, **overrides):
        return self.post("hint", **{"unit_key": "ejercicio_1:oveja", "hint_index": 0, **overrides})

    def state(self, run=None, activity=None):
        return self.client.get(reverse("activities:hint_state", args=[
            (activity or self.activity).pk, (run or self.run).pk]))

    def unlock(self):
        for _ in range(3):
            self.assertEqual(self.answer().status_code, 200)

    def test_umbral_http_y_contenido_privado_no_se_filtra(self):
        for failures in range(4):
            response = self.state()
            self.assertEqual(response.status_code, 200)
            state = response.json()["units"][0]
            self.assertEqual(state["failed_attempts"], failures)
            self.assertEqual(state["unlocked"], failures == 3)
            self.assertEqual(state["requested_hints"], [])
            self.assertNotContains(response, "Observa el ejemplo.")
            self.assertNotContains(response, "solution_categories")
            if failures < 3:
                self.assertEqual(self.hint().json()["code"], "hint_locked")
                self.answer()
        self.assertEqual(self.run.events.count(), 3)
        self.assertEqual(self.hint().json()["hint"], "Observa el ejemplo.")

    def test_estado_se_recupera_sin_crear_eventos_y_sin_proveedor(self):
        self.unlock()
        with patch("google.genai.Client", side_effect=AssertionError("No debe llamar al proveedor")):
            response = self.hint()
            self.assertEqual(response.status_code, 200)
            for _ in range(2):
                state = self.state()
                self.assertEqual(state.json()["units"][0]["requested_hints"], ["Observa el ejemplo."])
                self.assertNotContains(state, "Busca qué tienen en común.")
                self.assertIn("no-store", state.headers["Cache-Control"])
        self.assertEqual(self.run.events.count(), 4)

    def test_orden_agotamiento_y_uuid_idempotente(self):
        self.unlock()
        self.assertEqual(self.hint(hint_index=1).status_code, 409)
        key = str(uuid4())
        first = self.hint(event_id=key)
        self.assertTrue(first.json()["created"])
        self.assertFalse(self.hint(event_id=key).json()["created"])
        self.assertEqual(self.hint().status_code, 409)
        for index in (1, 2):
            self.assertEqual(self.hint(hint_index=index).status_code, 200)
        state = self.state().json()["units"][0]
        self.assertTrue(state["exhausted"])
        self.assertEqual(state["next_hint_index"], 3)
        self.assertEqual(len(state["requested_hints"]), 3)
        self.assertEqual(self.run.events.filter(kind="hint").count(), 3)

    def test_reenvio_respuesta_no_desbloquea_y_acierto_no_suma(self):
        key = str(uuid4())
        for _ in range(3):
            self.answer(event_id=key)
        self.answer(selection="animales")
        self.assertEqual(self.state().json()["units"][0]["failed_attempts"], 1)
        self.assertEqual(self.hint().status_code, 400)

    def test_estado_de_inicio_y_respuesta_es_canonico(self):
        response = self.client.post(reverse("activities:runs", args=[self.activity.pk]),
            json.dumps({"request_key": str(uuid4())}), content_type="application/json")
        self.assertEqual(response.json()["hint_state"], self.state().json())
        result = self.answer().json()
        self.assertEqual(result["hint_state"]["units"][0]["failed_attempts"], 1)
        self.assertEqual(result["hint_state"]["sequence"], 1)

    def test_aislamiento_de_unidades_ejecuciones_y_alumnos(self):
        self.unlock()
        self.assertEqual(self.hint(unit_key="ejercicio_1:manzana").status_code, 400)
        other, _ = self.publication()
        self.assertEqual(self.state(activity=other).status_code, 404)
        student = self.user("otro-estudiante-http-pistas", "estudiante")
        self.activity.students.add(student)
        self.client.force_login(student)
        self.assertEqual(self.state().status_code, 404)
        self.assertEqual(self.hint().status_code, 404)

    def test_revocacion_rol_correo_y_caducidad_se_comprueban_tambien_en_reenvios(self):
        self.unlock()
        key = str(uuid4())
        self.hint(event_id=key)
        self.activity.students.clear()
        self.assertEqual(self.state().status_code, 404)
        self.assertEqual(self.hint(event_id=key).status_code, 404)
        self.activity.students.add(self.student)
        self.student.emailaddress_set.update(verified=False)
        self.assertEqual(self.state().status_code, 403)
        self.assertEqual(self.hint(event_id=key).status_code, 403)
        self.student.emailaddress_set.update(verified=True)
        StudentActivityRun.objects.filter(pk=self.run.pk).update(
            created_at=self.run.created_at-timedelta(days=91), expires_at=self.run.expires_at-timedelta(days=91))
        self.assertEqual(self.state().status_code, 404)
        self.assertEqual(self.hint(event_id=key).status_code, 404)
        self.student.groups.clear()
        self.assertEqual(self.state().status_code, 403)

    def test_cierre_bloquea_pistas_nuevas_pero_conserva_reenvios_y_lectura(self):
        self.unlock()
        key = str(uuid4())
        self.hint(event_id=key)
        finish_run(request=self.request(), activity_id=self.activity.pk, run_id=self.run.pk)
        self.assertEqual(self.hint(hint_index=1).status_code, 409)
        self.assertEqual(self.hint(event_id=key).status_code, 200)
        state = self.state().json()
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["units"][0]["requested_hints"], ["Observa el ejemplo."])

    def test_uuid_conflictivo_indices_invalidos_y_contador_cliente_no_se_aceptan(self):
        self.unlock()
        event = self.run.events.first()
        self.assertEqual(self.hint(event_id=str(event.pk)).status_code, 409)
        for index in (True, -1, 3, "0"):
            self.assertEqual(self.hint(hint_index=index).status_code, 400)
        self.assertEqual(self.hint(event_id="invalido").status_code, 400)
        self.assertEqual(self.hint(failed_attempts=3).status_code, 400)
        self.assertEqual(self.hint(unit_key="ajena").status_code, 400)
        self.assertEqual(self.run.events.count(), 3)

    def test_csrf_y_estado_get_sin_mutaciones(self):
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.student)
        self.assertEqual(csrf.post(reverse("activities:hint", args=[self.activity.pk]),
            "{}", content_type="application/json").status_code, 403)
        self.assertEqual(self.state().status_code, 200)
        self.assertEqual(self.run.events.count(), 0)
        self.assertEqual(StudentActivityRun.objects.count(), 1)

    def test_plantilla_oculta_solo_para_alumno_y_nueva_practica_no_hereda_pistas(self):
        response = self.client.get(reverse("activities:play", args=[self.activity.pk]))
        self.assertContains(response, 'aria-controls="hint-text" hidden disabled')
        self.assertNotContains(response, "Observa el ejemplo.")
        self.unlock()
        self.hint()
        finish_run(request=self.request(), activity_id=self.activity.pk, run_id=self.run.pk)
        following, _ = self.start()
        state = self.state(run=following).json()["units"][0]
        self.assertFalse(state["unlocked"])
        self.assertEqual(state["failed_attempts"], 0)
        self.assertEqual(state["requested_hints"], [])
