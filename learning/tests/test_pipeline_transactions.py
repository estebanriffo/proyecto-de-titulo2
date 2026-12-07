from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from unittest.mock import Mock, patch
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, transaction
from django.utils import timezone

from adaptations.models import GeminiRequest
from learning.models import LearningAnalysis
from learning.provider import SimulatedLearningProvider
from learning.services import finish_run, submit_answer
from learning.worker import process_analysis
from .fixtures import RunTransactionFixture


class PipelineTransactionTests(RunTransactionFixture):
    def answered_report(self):
        run, _ = self.start()
        submit_answer(request=self.request(), activity_id=self.activity.pk, run_id=run.pk,
            event_id=uuid4(), item_id="ejercicio_1", element_id="oveja", selection="animales")
        finish_run(request=self.request(), activity_id=self.activity.pk, run_id=run.pk)
        return LearningAnalysis.objects.get(trigger_run=run), GeminiRequest.objects.get(analysis__trigger_run=run)

    def parallel(self, function):
        barrier = Barrier(2, timeout=15)
        def execute(index):
            close_old_connections()
            try:
                barrier.wait()
                return function(index)
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as executor:
            return list(executor.map(execute, range(2)))

    def test_dos_cierres_reservan_una_sola_solicitud(self):
        run, _ = self.start()
        results = self.parallel(lambda _: finish_run(request=self.request(), activity_id=self.activity.pk, run_id=run.pk)[1])
        self.assertCountEqual(results, [True, False])
        self.assertEqual(LearningAnalysis.objects.count(), 1)
        self.assertEqual(GeminiRequest.objects.count(), 1)

    def test_trabajador_rechaza_transaccion_externa_sin_reservar_la_llamada(self):
        report, job = self.answered_report()
        provider = Mock()
        with transaction.atomic(), self.assertRaises(RuntimeError):
            process_analysis(job.pk, provider=provider)
        provider.generate.assert_not_called()
        job.refresh_from_db()
        self.assertEqual(job.status, "pending")
        self.assertIsNone(job.started_at)

    def test_revocacion_concurrente_al_reservar_no_bloquea_el_cierre(self):
        run, _ = self.start()
        original_save = GeminiRequest.save
        def revoke(job, *args, **kwargs):
            def clear_role():
                close_old_connections()
                try: self.teacher.groups.clear()
                finally: connection.close()
            with ThreadPoolExecutor(max_workers=1) as executor:
                executor.submit(clear_role).result(timeout=10)
            return original_save(job, *args, **kwargs)
        with patch.object(GeminiRequest, "save", revoke):
            closed, _ = finish_run(request=self.request(), activity_id=self.activity.pk, run_id=run.pk)
        self.assertEqual(closed.status, "completed")
        self.assertFalse(LearningAnalysis.objects.exists())
        self.assertFalse(GeminiRequest.objects.exists())

    def test_respuesta_y_cierre_simultaneos_no_dejan_eventos_posteriores_al_corte(self):
        run, _ = self.start()
        def act(index):
            if index:
                return finish_run(request=self.request(), activity_id=self.activity.pk, run_id=run.pk)[0].status
            try:
                submit_answer(request=self.request(), activity_id=self.activity.pk, run_id=run.pk, event_id=uuid4(),
                    item_id="ejercicio_1", element_id="oveja", selection="animales")
                return "recorded"
            except ValidationError:
                return "closed"
        self.parallel(act)
        report = LearningAnalysis.objects.get(trigger_run=run)
        self.assertFalse(run.events.filter(created_at__gt=report.cutoff_at).exists())

    def test_dos_trabajadores_no_duplican_el_proveedor_y_la_llamada_no_bloquea_cuenta(self):
        report, job = self.answered_report()
        def generate(projection):
            self.assertTrue(connection.get_autocommit())
            def lock():
                close_old_connections()
                try:
                    with transaction.atomic(): type(self.teacher).objects.select_for_update(nowait=True).get(pk=self.teacher.pk)
                finally: connection.close()
            with ThreadPoolExecutor(max_workers=1) as executor: executor.submit(lock).result(timeout=10)
            return SimulatedLearningProvider().generate(projection)
        provider = Mock(generate=Mock(side_effect=generate))
        results = self.parallel(lambda _: process_analysis(job.pk, provider=provider))
        self.assertIn("succeeded", results)
        provider.generate.assert_called_once()
        report.refresh_from_db()
        self.assertEqual(report.status, "draft")

    def test_dos_informes_del_mismo_docente_comparten_exclusion(self):
        report1, job1 = self.answered_report()
        report2, job2 = self.answered_report()
        entered, release = Event(), Event()
        def generate(projection):
            entered.set()
            if not release.wait(timeout=15): raise RuntimeError("Espera ficticia agotada")
            return SimulatedLearningProvider().generate(projection)
        def execute(job, provider):
            close_old_connections()
            try: return process_analysis(job.pk, provider=provider)
            finally: connection.close()
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(execute, job1, Mock(generate=generate))
            try:
                self.assertTrue(entered.wait(timeout=10))
                other = Mock(wraps=SimulatedLearningProvider())
                second = executor.submit(execute, job2, other)
                self.assertEqual(second.result(timeout=10), "pending")
                other.generate.assert_not_called()
            finally: release.set()
            self.assertEqual(first.result(timeout=10), "succeeded")
