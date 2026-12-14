import json
from copy import deepcopy
from unittest.mock import patch
from uuid import uuid4

from django.test import Client, override_settings
from django.urls import reverse
from django.core.exceptions import ValidationError

from adaptations.models import GeminiRequest
from learning.models import StudentActivityRun, StudentInteractionEvent, LearningAnalysis
from learning.metrics import run_metrics
from learning.services import submit_answer, finish_run
from .fixtures import RunFixture


@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False)
class RuntimeTests(RunFixture):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.student)

    def post(self, name, data, activity=None):
        return self.client.post(reverse(f"activities:{name}", args=[(activity or self.activity).pk]), json.dumps(data), content_type="application/json")

    def answer(self, run, **changes):
        data = {"run_id": str(run.pk), "event_id": str(uuid4()), "item_id": "ejercicio_1", "element_id": "oveja", "selection": "animales"}
        data.update(changes)
        return self.post("attempt", data)

    def test_get_no_crea_ejecuciones_y_proyeccion_no_contiene_soluciones(self):
        response = self.client.get(reverse("activities:play", args=[self.activity.pk]))
        self.assertContains(response, "Finalizar actividad")
        self.assertContains(response, "learning/player.js")
        self.assertNotContains(response, "solution_categories")
        self.assertFalse(StudentActivityRun.objects.exists())
        response = self.client.get(reverse("activities:content", args=[self.activity.pk]))
        self.assertNotIn("solution_categories", response.json()["items"][0])
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_inicio_reanudacion_reenvio_evento_y_resultado_no_declarable(self):
        key = str(uuid4())
        first = self.post("runs", {"request_key": key})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(self.post("runs", {"request_key": key}).json()["run_id"], first.json()["run_id"])
        run = StudentActivityRun.objects.get()
        event = str(uuid4())
        self.assertFalse(self.answer(run, event_id=event, selection="frutas").json()["is_correct"])
        self.assertFalse(self.answer(run, event_id=event).json()["is_correct"])
        self.assertEqual(run.events.count(), 1)
        self.assertEqual(self.answer(run, is_correct=True).status_code, 400)
        self.assertEqual(self.post("runs", {"request_key": str(uuid4()), "student_id": self.other.pk}).status_code, 400)
        self.assertEqual(set(StudentInteractionEvent._meta.get_field(name).name for name in ["unit_key", "is_correct"]), {"unit_key", "is_correct"})
        self.assertNotIn("selection", [field.name for field in StudentInteractionEvent._meta.fields])

    def test_evalua_los_cuatro_formatos_y_descarta_selecciones(self):
        for kind, selection, element in (("relacionar", "animales", "oveja"), ("clasificar", "animales", "oveja"),
            ("elegir", "animales", None), ("ordenar", ["paso_1", "paso_2", "paso_3"], None)):
            with self.subTest(kind=kind):
                activity, _ = self.publication(kind)
                run, _ = self.start(activity_id=activity.pk)
                result = self.post("attempt", {"run_id": str(run.pk), "event_id": str(uuid4()), "item_id": "ejercicio_1", "element_id": element, "selection": selection}, activity)
                self.assertEqual(result.status_code, 200)
                self.assertTrue(result.json()["is_correct"])
                self.assertEqual(run.events.count(), 1)

    def test_pista_habilitada_por_unidad_uuid_repetido_no_duplica(self):
        activity, _ = self.publication(supports={**self.adaptation.supports, "graded_hints": True})
        run, _ = self.start(activity_id=activity.pk)
        for _ in range(3):
            self.post("attempt", {"run_id": str(run.pk), "event_id": str(uuid4()), "item_id": "ejercicio_1",
                "element_id": "oveja", "selection": "frutas"}, activity)
        payload = {"run_id": str(run.pk), "event_id": str(uuid4()), "unit_key": "ejercicio_1:oveja", "hint_index": 0}
        for _ in range(2): self.assertEqual(self.post("hint", payload, activity).status_code, 200)
        self.assertEqual(run.events.count(), 4)
        for value in (True, -1, 3):
            self.assertEqual(self.post("hint", {**payload, "event_id": str(uuid4()), "hint_index": value}, activity).status_code, 400)
        other_run, _ = self.start()
        self.assertEqual(self.post("hint", {**payload, "run_id": str(other_run.pk)}, self.activity).status_code, 400)

    def test_cierre_unico_incompleto_y_sin_proveedor_conserva_datos_y_caducidad(self):
        run, _ = self.start()
        self.answer(run)
        expiry = run.expires_at
        url = reverse("activities:finish", args=[self.activity.pk, run.pk])
        with patch("google.genai.Client", side_effect=AssertionError("No debe llamar al cerrar")):
            for _ in range(2): self.assertEqual(self.client.post(url, "{}", content_type="application/json").status_code, 200)
        run.refresh_from_db()
        self.assertEqual(run.status, "completed")
        self.assertEqual(run.expires_at, expiry)
        self.assertEqual(LearningAnalysis.objects.count(), 1)
        self.assertEqual(GeminiRequest.objects.count(), 1)
        self.assertEqual(run.events.count(), 1)
        result = self.client.post(url, "{}", content_type="application/json").json()
        self.assertIn("sin resolver", result["message"])
        self.assertEqual(result["metrics"]["units_answered"], 1)
        self.assertEqual(self.answer(run).status_code, 409)

    def test_cierre_sin_respuestas_crea_solicitud_y_nuevo_inicio_explicitamente_distinto(self):
        key = str(uuid4())
        run_id = self.post("runs", {"request_key": key}).json()["run_id"]
        run = StudentActivityRun.objects.get(pk=run_id)
        finish_run(request=self.request(), activity_id=self.activity.pk, run_id=run.pk)
        self.assertEqual(self.post("runs", {"request_key": key}).json()["run_id"], run_id)
        next_id = self.post("runs", {"request_key": str(uuid4())}).json()["run_id"]
        self.assertNotEqual(next_id, run_id)
        self.assertEqual(run_metrics(run)["first_correct_fraction"]["percent"], None)

    def test_cierre_y_preparacion_de_solicitud_se_revierten_juntos_si_falla_db(self):
        run, _ = self.start()
        with patch("adaptations.models.GeminiRequest.save", side_effect=RuntimeError("fallo ficticio")), self.assertRaises(RuntimeError):
            finish_run(request=self.request(), activity_id=self.activity.pk, run_id=run.pk)
        run.refresh_from_db()
        self.assertEqual(run.status, "in_progress")
        self.assertFalse(LearningAnalysis.objects.exists())

    def test_no_hay_destinatario_autorizado_no_bloquea_cierre_ni_encola_datos(self):
        run, _ = self.start()
        self.teacher.groups.clear()
        run, _ = finish_run(request=self.request(), activity_id=self.activity.pk, run_id=run.pk)
        self.assertEqual(run.status, "completed")
        self.assertFalse(LearningAnalysis.objects.exists())

    def test_csrf_sesion_asignacion_y_revocacion_en_cada_operacion(self):
        run, _ = self.start()
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.student)
        self.assertEqual(csrf.post(reverse("activities:runs", args=[self.activity.pk]), "{}", content_type="application/json").status_code, 403)
        self.activity.students.clear()
        self.assertEqual(self.answer(run).status_code, 404)
        self.assertEqual(self.client.get(reverse("activities:content", args=[self.activity.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("activities:finish", args=[self.activity.pk, run.pk]), "{}", content_type="application/json").status_code, 404)
        self.client.force_login(self.teacher)
        self.assertEqual(self.post("runs", {"request_key": str(uuid4())}).status_code, 403)

    def test_cifras_diferencian_cobertura_acierto_inicial_resolucion_y_pistas(self):
        run, _ = self.start()
        self.answer(run, selection="frutas")
        self.answer(run)
        self.answer(run)
        metrics = run_metrics(run)
        self.assertEqual((metrics["units_expected"], metrics["units_answered"], metrics["first_attempt_correct"], metrics["units_resolved"]), (2, 1, 0, 1))
        self.assertEqual(metrics["answered_fraction"]["percent"], 50)
        self.assertEqual(metrics["first_correct_fraction"]["denominator"], 1)
        self.assertEqual((metrics["correct_attempts"], metrics["incorrect_attempts"]), (2, 1))
