from datetime import timedelta
from io import StringIO
from unittest.mock import Mock, patch

from django.core.management import call_command, CommandError
from django.test import override_settings
from django.utils import timezone

from adaptations.models import GeminiRequest
from learning.access import visible_analyses, visible_runs
from learning.models import LearningAnalysis, StudentActivityRun, StudentInteractionEvent, StudentRunStartRequest
from learning.provider import SimulatedLearningProvider
from learning.retention import purge_learning_data
from learning.worker import process_analysis
from .test_analysis_pipeline import PipelineFixture


@override_settings(GEMINI_ENABLED=False, SECURE_SSL_REDIRECT=False)
class RetentionTests(PipelineFixture):
    def age(self, run):
        shift = timedelta(days=91)
        StudentActivityRun.objects.filter(pk=run.pk).update(created_at=run.created_at-shift,
            completed_at=run.completed_at-shift if run.completed_at else None, expires_at=run.expires_at-shift)

    def test_limite_exacto_90_dias_oculta_y_elimina_ejecucion_eventos_y_claves(self):
        report, job = self.report_with_answers()
        run = report.trigger_run
        self.assertLessEqual(run.expires_at-run.created_at, timedelta(days=90))
        with patch("django.utils.timezone.now", return_value=run.expires_at):
            self.assertFalse(visible_runs(self.teacher).filter(pk=run.pk).exists())
            self.assertFalse(visible_analyses(self.teacher).filter(pk=report.pk).exists())
            result = purge_learning_data(batch_size=1)
        self.assertGreaterEqual(result["runs"], 1)
        self.assertEqual(result["events"], 1)
        self.assertEqual(result["requests"], 1)
        self.assertFalse(StudentActivityRun.objects.filter(pk=run.pk).exists())
        self.assertFalse(StudentInteractionEvent.objects.filter(run_id=run.pk).exists())
        self.assertFalse(StudentRunStartRequest.objects.filter(run_id=run.pk).exists())
        self.assertFalse(GeminiRequest.objects.filter(pk=job.pk).exists())

    def test_evidencia_vencida_elimina_informe_mas_reciente_y_todas_sus_solicitudes(self):
        report, job = self.report_with_answers()
        process_analysis(job.pk, provider=SimulatedLearningProvider())
        self.age(self.history)
        # Incluso ante una caducidad derivada incoherente, se consulta el conjunto de evidencia.
        self.assertGreater(report.expires_at, timezone.now())
        self.assertFalse(visible_analyses(self.teacher).filter(pk=report.pk).exists())
        result = purge_learning_data()
        self.assertEqual(result["analyses"], 1)
        self.assertFalse(LearningAnalysis.objects.filter(pk=report.pk).exists())
        self.assertFalse(GeminiRequest.objects.filter(pk=job.pk).exists())
        self.assertTrue(StudentActivityRun.objects.filter(pk=report.trigger_run_id).exists())
        self.assertTrue(self.activity.students.filter(pk=self.student.pk).exists())

    def test_conserva_resultados_informes_usuarios_y_actividades_vigentes(self):
        report, job = self.report_with_answers()
        process_analysis(job.pk, provider=SimulatedLearningProvider())
        result = purge_learning_data()
        self.assertEqual(result["runs"]+result["analyses"]+result["requests"], 0)
        self.assertTrue(visible_analyses(self.teacher).filter(pk=report.pk).exists())
        self.assertTrue(type(self.student).objects.filter(pk=self.student.pk).exists())

    def test_informe_caducado_solo_no_elimina_ejecuciones_vigentes(self):
        report, _ = self.report_with_answers()
        shift = timedelta(days=91)
        LearningAnalysis.objects.filter(pk=report.pk).update(created_at=report.created_at-shift,
            cutoff_at=report.cutoff_at-shift, expires_at=report.expires_at-shift)
        result = purge_learning_data()
        self.assertEqual((result["runs"], result["analyses"]), (0, 1))
        self.assertTrue(StudentActivityRun.objects.filter(pk=report.trigger_run_id).exists())

    def test_elimina_ejecuciones_abiertas_y_abandonadas_sin_informes(self):
        run, _ = self.start()
        self.age(run)
        self.assertEqual(purge_learning_data()["runs"], 1)
        run, _ = self.start()
        run.status = "abandoned"
        run.save(update_fields=["status"])
        self.age(run)
        self.assertEqual(purge_learning_data()["runs"], 1)

    def test_dry_run_y_comando_no_mutan_ni_registran_identidades(self):
        report, _ = self.report_with_answers()
        self.age(report.trigger_run)
        output = StringIO()
        call_command("purge_learning_data", dry_run=True, stdout=output)
        self.assertIn("ejecuciones=1", output.getvalue())
        self.assertNotIn(self.student.email, output.getvalue())
        self.assertNotIn(str(report.pk), output.getvalue())
        self.assertTrue(LearningAnalysis.objects.filter(pk=report.pk).exists())
        call_command("purge_learning_data", batch_size=1, stdout=StringIO())
        self.assertFalse(LearningAnalysis.objects.filter(pk=report.pk).exists())
        self.assertEqual(purge_learning_data()["runs"], 0)

    def test_fallo_revierte_borrado_de_informes_y_solicitudes(self):
        report, job = self.report_with_answers()
        self.age(report.trigger_run)
        from learning.models import StudentActivityRunQuerySet
        with patch.object(StudentActivityRunQuerySet, "delete", side_effect=RuntimeError("Fallo ficticio")):
            with self.assertRaises(RuntimeError):
                purge_learning_data()
        self.assertTrue(LearningAnalysis.objects.filter(pk=report.pk).exists())
        self.assertTrue(GeminiRequest.objects.filter(pk=job.pk).exists())

    def test_rechaza_lotes_invalidos(self):
        for size in (0, 1001):
            with self.assertRaises(CommandError):
                call_command("purge_learning_data", batch_size=size, stdout=StringIO())

    def test_trabajador_limpia_al_inicio_y_cada_hora_sin_espera_real(self):
        path = "learning.management.commands.process_learning_analyses."
        result = {"runs": 0, "analyses": 0, "requests": 0, "busy": False}
        with patch(path+"purge_learning_data", return_value=result) as purge, \
                patch(path+"process_batch", return_value=[]), \
                patch(path+"time.monotonic", side_effect=[0, 0, 3599, 3600, 3600]), \
                patch(path+"time.sleep", side_effect=[None, None, KeyboardInterrupt]):
            call_command("process_learning_analyses", stdout=StringIO())
        self.assertEqual(purge.call_count, 2)

    def test_respuesta_en_curso_descartada_si_limpieza_elimina_datos(self):
        report, job = self.report_with_answers()
        def generate(projection):
            self.age(report.trigger_run)
            purge_learning_data()
            return SimulatedLearningProvider().generate(projection)
        self.assertEqual(process_analysis(job.pk, provider=Mock(generate=generate)), "removed")
        self.assertFalse(LearningAnalysis.objects.filter(pk=report.pk).exists())

    def test_lote_largo_comprueba_mantenimiento_entre_solicitudes(self):
        from learning.worker import process_batch
        self.report_with_answers()
        self.report_with_answers()
        maintenance = Mock()
        with patch("learning.worker.process_analysis", return_value="pending"):
            self.assertEqual(process_batch(maintenance=maintenance), ["pending", "pending"])
        self.assertEqual(maintenance.call_count, 2)
