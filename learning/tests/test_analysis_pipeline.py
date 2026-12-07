import io
import json
from copy import deepcopy
from datetime import timedelta
from unittest.mock import Mock, patch

from django.core.exceptions import ValidationError, PermissionDenied
from django.core.management import call_command
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from adaptations.models import GeminiRequest
from adaptations.services.gemini import ProviderFailure, Proposal
from learning.analysis import prepare_analysis, provider_projection, _projection
from learning.models import LearningAnalysis, LearningAnalysisEvidence
from learning.provider import SimulatedLearningProvider
from learning.schemas import validate_analysis_content
from learning.services import record_interaction_event
from learning.worker import process_analysis
from .test_analyses import AnalysisFixture


class PipelineFixture(AnalysisFixture):
    def report_with_answers(self):
        # La referencia de esta fixture ya está cerrada; prepara otra con eventos reales.
        run, _ = self.start()
        record_interaction_event(request=self.request(), run_id=run.pk, event_id=__import__('uuid').uuid4(),
            unit_key="ejercicio_1:oveja", kind="answer", evaluated_correctness=True)
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        report = LearningAnalysis.objects.create(trigger_run=run)
        job = GeminiRequest.objects.create(requested_by=self.teacher, purpose="analysis", analysis=report, analysis_revision=1)
        return report, job


@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False)
class AnalysisPipelineTests(PipelineFixture):
    def test_contexto_sin_identidad_ni_fechas_exactas_y_evidencia_anterior_al_corte(self):
        report, job = self.report_with_answers()
        later = self.completed_run()
        report = prepare_analysis(report.pk)
        self.assertNotIn(later.pk, list(report.source_runs.values_list("pk", flat=True)))
        projection = provider_projection(report)
        encoded = json.dumps(projection)
        for private in (self.student.email, str(self.student.pk) + '@', str(report.trigger_run_id), str(self.activity.pk), report.cutoff_at.isoformat(), "run_id", "student_id", "activity_id"):
            self.assertNotIn(private, encoded)
        self.assertLessEqual(len(encoded), 30000)
        self.assertEqual(projection["runs_count"], 3)
        self.assertEqual(report.expires_at, self.history.expires_at)
        self.assertEqual(projection["runs"][-1]["metrics"]["units_answered"], 1)

    def test_limites_de_historia_y_actividades_y_recorte_por_permiso(self):
        other_activity, _ = self.publication()
        self.completed_run(activity=other_activity)
        report, _ = self.report_with_answers()
        with override_settings(LEARNING_ANALYSIS_HISTORY_LIMIT=2, LEARNING_ANALYSIS_ACTIVITY_LIMIT=1):
            report = prepare_analysis(report.pk)
        self.assertEqual(report.source_runs.count(), 2)
        self.assertEqual(provider_projection(report)["activities_count"], 1)
        self.assertTrue(provider_projection(report)["limitations"]["limited_by_size"])

    def test_historial_de_otro_docente_no_se_combina(self):
        other_activity, _ = self.publication()
        foreign = self.completed_run(activity=other_activity)
        from activities.models import Activity
        Activity.objects.filter(pk=other_activity.pk).update(owner=self.other)
        report, _ = self.report_with_answers()
        report = prepare_analysis(report.pk)
        self.assertNotIn(foreign.pk, report.source_runs.values_list("pk", flat=True))
        self.assertTrue(provider_projection(report)["limitations"]["limited_by_permissions"])

    def test_evidencia_vencida_se_excluye_y_instantanea_fijada_no_cambia(self):
        from learning.models import StudentActivityRun
        # Mantiene las restricciones temporales al desplazar el intento anterior completo.
        shift = timedelta(days=91)
        StudentActivityRun.objects.filter(pk=self.history.pk).update(created_at=self.history.created_at-shift,
            completed_at=self.history.completed_at-shift, expires_at=self.history.expires_at-shift)
        report, _ = self.report_with_answers()
        report = prepare_analysis(report.pk)
        self.assertNotIn(self.history.pk, report.source_runs.values_list("pk", flat=True))
        self.assertTrue(provider_projection(report)["limitations"]["limited_by_expiry"])
        snapshot = deepcopy(report.evidence_snapshot)
        self.completed_run()
        self.assertEqual(prepare_analysis(report.pk).evidence_snapshot, snapshot)

    def test_trabajador_simulado_guarda_propuesta_pendiente_de_revision_y_no_duplica(self):
        report, job = self.report_with_answers()
        provider = Mock(wraps=SimulatedLearningProvider())
        self.assertEqual(process_analysis(job.pk, provider=provider), "succeeded")
        self.assertEqual(process_analysis(job.pk, provider=provider), "succeeded")
        provider.generate.assert_called_once()
        report.refresh_from_db()
        self.assertEqual(report.status, "draft")
        self.assertEqual(report.model_id, "simulated-learning")
        self.assertEqual(report.prompt_version, "learning-analysis-v1")
        self.assertIsNone(report.reviewed_by_id)
        self.assertTrue(report.content["observations"][0]["evidence_refs"])

    def test_sin_respuestas_estado_insuficiente_y_ninguna_llamada(self):
        report = self.analysis()
        job = GeminiRequest.objects.create(requested_by=self.teacher, purpose="analysis", analysis=report, analysis_revision=1)
        provider = Mock()
        process_analysis(job.pk, provider=provider)
        provider.generate.assert_not_called()
        report.refresh_from_db(); job.refresh_from_db()
        self.assertEqual(report.status, "insufficient_data")
        self.assertIsNone(job.started_at)

    def test_gemini_deshabilitado_mantiene_pendiente_y_no_consume(self):
        report, job = self.report_with_answers()
        with patch("google.genai.Client") as client:
            self.assertEqual(process_analysis(job.pk), "pending")
        client.assert_not_called()
        report.refresh_from_db(); job.refresh_from_db()
        self.assertEqual(report.error_code, "configuration_pending")
        self.assertIsNone(job.started_at)

    def test_espera_cuota_sin_iniciar_llamada(self):
        first, job = self.report_with_answers()
        process_analysis(job.pk, provider=SimulatedLearningProvider())
        report, waiting = self.report_with_answers()
        provider = Mock(wraps=SimulatedLearningProvider())
        with override_settings(GEMINI_REQUESTS_PER_MINUTE=1):
            self.assertEqual(process_analysis(waiting.pk, provider=provider), "pending")
        provider.generate.assert_not_called()
        waiting.refresh_from_db(); report.refresh_from_db()
        self.assertIsNotNone(waiting.next_eligible_at)
        self.assertEqual(report.error_code, "quota_reached")

    def test_error_de_red_es_desconocido_y_no_se_reintenta(self):
        report, job = self.report_with_answers()
        provider = Mock(generate=Mock(side_effect=ProviderFailure("network_error", unknown=True)))
        self.assertEqual(process_analysis(job.pk, provider=provider), "unknown")
        self.assertEqual(process_analysis(job.pk, provider=provider), "unknown")
        provider.generate.assert_called_once()
        report.refresh_from_db()
        self.assertEqual(report.status, "error")
        self.assertEqual(report.content, {})

    def test_perdida_de_autorizacion_durante_llamada_no_guarda_narrativa(self):
        report, job = self.report_with_answers()
        def revoke(projection):
            self.activity.students.clear()
            return SimulatedLearningProvider().generate(projection)
        self.assertEqual(process_analysis(job.pk, provider=Mock(generate=revoke)), "error")
        report.refresh_from_db()
        self.assertEqual(report.status, "invalidated")
        self.assertEqual(report.content, {})

    def test_respuesta_tardia_no_sustituye_resultado_vencido(self):
        report, job = self.report_with_answers()
        def late(projection):
            GeminiRequest.objects.filter(pk=job.pk).update(lease_expires_at=timezone.now()-timedelta(seconds=1))
            return SimulatedLearningProvider().generate(projection)
        self.assertEqual(process_analysis(job.pk, provider=Mock(generate=late)), "unknown")
        report.refresh_from_db()
        self.assertEqual((report.status, report.error_code, report.content), ("error", "expired", {}))

    def test_respuesta_invalida_no_modifica_resultados_del_estudiante(self):
        report, job = self.report_with_answers()
        provider = Mock(generate=Mock(return_value=Proposal({"summary": "respuesta sin esquema"}, "fake")))
        self.assertEqual(process_analysis(job.pk, provider=provider), "error")
        report.refresh_from_db()
        self.assertEqual(report.content, {})
        self.assertEqual(report.trigger_run.events.count(), 1)

    def test_eliminacion_del_estudiante_durante_llamada_descarta_resultado(self):
        report, job = self.report_with_answers()
        job_id = job.pk
        def remove(projection):
            self.student.delete()
            return SimulatedLearningProvider().generate(projection)
        self.assertEqual(process_analysis(job_id, provider=Mock(generate=remove)), "removed")
        self.assertFalse(LearningAnalysis.objects.filter(pk=report.pk).exists())
        self.assertFalse(GeminiRequest.objects.filter(pk=job_id).exists())

    def test_comando_once_acotado_y_simulacion_controlada(self):
        report, job = self.report_with_answers()
        output = io.StringIO()
        with override_settings(ADAPTATION_ALLOW_SIMULATED_PROVIDER=True):
            call_command("process_learning_analyses", once=True, simulated=True, limit=1, stdout=output)
        self.assertIn("finalizadas: 1", output.getvalue())
        from django.core.management.base import CommandError
        with override_settings(ADAPTATION_ALLOW_SIMULATED_PROVIDER=False), self.assertRaises(CommandError):
            call_command("process_learning_analyses", once=True, simulated=True)

    def test_estado_visible_sin_narrativa_y_con_permiso_actual(self):
        from django.urls import reverse
        report, job = self.report_with_answers()
        self.client.force_login(self.teacher)
        url = reverse("learning:analysis_status", args=[report.pk])
        response = self.client.get(url)
        self.assertContains(response, "sin configurar")
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(url).status_code, 403)


class AnalysisSchemaTests(SimpleTestCase):
    def content(self):
        return SimulatedLearningProvider().generate({"evidence_refs": ["r1"], "runs_count": 1}).content

    def test_esquema_referencias_desconocidas_identidades_codigo_y_limites(self):
        self.assertEqual(validate_analysis_content(self.content(), ["r1"])["schema_version"], "aprendo.learning-analysis.v1")
        for change in ({"summary": "a"*1501}, {"summary": "persona@example.invalid"}, {"summary": "<script>x</script>"},
            {"summary": "```python print(1)```"}, {"summary": "__import__('os').system('operacion')"},
            {"student_id": 1}, {"observations": [{"text": "Observación", "evidence_refs": ["r2"]}]},
            {"observations": [{"text": "Observación", "evidence_refs": ["r1", "r1"]}]}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                validate_analysis_content({**self.content(), **change}, ["r1"])
        self.assertIn("no permite describir evolución", " ".join(self.content()["limitations"]))

    def test_contexto_extenso_se_agrupa_sin_identificadores_y_senala_recorte(self):
        entries = [{"ref": f"r{i+1}", "run_id": "uuid-interno", "activity_id": "id-interno", "activity_ref": "a1",
            "objective": "x"*1000, "format": "clasificar", "supports": {}, "content_variant": "v1",
            "metrics": {"units_expected": 2, "units_answered": 1, "first_attempt_correct": 0, "units_resolved": 1,
                "correct_attempts": 1, "incorrect_attempts": 1, "hints_requested": 1, "detail": "x"*1000}} for i in range(20)]
        result = _projection(entries, {})
        self.assertIn("activity_groups", result)
        self.assertTrue(result["limitations"]["grouped_for_size"])
        self.assertNotIn("uuid-interno", json.dumps(result))
        self.assertEqual(result["activity_groups"][0]["totals_over_runs"]["units_answered"], 20)
