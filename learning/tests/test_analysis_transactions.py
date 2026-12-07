from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.core.exceptions import ValidationError
from django.db import IntegrityError, close_old_connections, connection, transaction
from django.test import override_settings
from django.utils import timezone

from learning.models import LearningAnalysis, LearningAnalysisEvidence

from .fixtures import RunTransactionFixture


class AnalysisTransactionTests(RunTransactionFixture):
    def completed_run(self):
        run, _ = self.start()
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        return run

    def setUp(self):
        super().setUp()
        self.history = [self.completed_run(), self.completed_run()]
        self.trigger = self.completed_run()

    def parallel(self, function, values):
        barrier = Barrier(len(values), timeout=15)

        def execute(value):
            close_old_connections()
            try:
                barrier.wait()
                try:
                    return function(value)
                except (ValidationError, IntegrityError):
                    return "rejected"
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=len(values)) as executor:
            return list(executor.map(execute, values))

    def test_creaciones_concurrentes_reservan_un_informe_por_referencia(self):
        def create(_):
            return LearningAnalysis.objects.create(trigger_run_id=self.trigger.pk).pk

        results = self.parallel(create, [1, 2])
        self.assertEqual(results.count("rejected"), 1)
        self.assertEqual(LearningAnalysis.objects.count(), 1)
        self.assertEqual(LearningAnalysisEvidence.objects.count(), 1)

    @override_settings(LEARNING_ANALYSIS_HISTORY_LIMIT=2)
    def test_evidencias_concurrentes_no_superan_limite_y_caducidad_corresponde_a_las_aceptadas(self):
        analysis = LearningAnalysis.objects.create(trigger_run=self.trigger)

        def attach(run):
            return LearningAnalysisEvidence.objects.create(analysis_id=analysis.pk, run_id=run.pk).pk

        results = self.parallel(attach, self.history)
        self.assertEqual(results.count("rejected"), 1)
        analysis.refresh_from_db()
        self.assertEqual(analysis.source_runs.count(), 2)
        self.assertEqual(analysis.expires_at, min(run.expires_at for run in analysis.source_runs.all()))

    def test_rollback_no_deja_informe_sin_evidencia_de_referencia(self):
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                LearningAnalysis.objects.create(trigger_run=self.trigger)
                raise RuntimeError("Fallo ficticio para comprobar creación atómica")
        connection.close()
        self.assertFalse(LearningAnalysis.objects.exists())
        self.assertFalse(LearningAnalysisEvidence.objects.exists())

    def test_rollback_de_evidencia_restaura_tambien_la_caducidad_del_informe(self):
        analysis = LearningAnalysis.objects.create(trigger_run=self.trigger)
        expiry = analysis.expires_at
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                LearningAnalysisEvidence.objects.create(analysis=analysis, run=self.history[0])
                raise RuntimeError("Fallo ficticio de incorporación de evidencia")
        connection.close()
        analysis.refresh_from_db()
        self.assertEqual(analysis.expires_at, expiry)
        self.assertEqual(list(analysis.source_runs.all()), [self.trigger])
