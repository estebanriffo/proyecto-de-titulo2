from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, transaction
from django.utils import timezone

from learning.models import StudentActivityRun, StudentRunStartRequest

from .fixtures import RunTransactionFixture


class StudentRunTransactionTests(RunTransactionFixture):
    def concurrent_starts(self, jobs):
        barrier = Barrier(len(jobs), timeout=15)

        def start(job):
            close_old_connections()
            try:
                barrier.wait()
                try:
                    run, created = self.start(**job)
                except ValidationError as error:
                    return error.code
                return run.pk, created
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
            return list(executor.map(start, jobs))

    def test_misma_clave_concurrente_produce_una_sola_ejecucion(self):
        key = uuid4()
        results = self.concurrent_starts([{"request_key": key}, {"request_key": key}])
        self.assertEqual(results[0][0], results[1][0])
        self.assertCountEqual([result[1] for result in results], [True, False])
        self.assertEqual(StudentActivityRun.objects.count(), 1)
        self.assertEqual(StudentRunStartRequest.objects.count(), 1)

    def test_claves_distintas_simultaneas_comparten_abierta_y_no_duplican_tras_cierre(self):
        keys = [uuid4(), uuid4()]
        results = self.concurrent_starts([{"request_key": key} for key in keys])
        self.assertEqual(results[0][0], results[1][0])
        self.assertCountEqual([result[1] for result in results], [True, False])
        run = StudentActivityRun.objects.get()
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        for key in keys:
            replay, created = self.start(request_key=key)
            self.assertFalse(created)
            self.assertEqual(replay.pk, run.pk)
        self.assertEqual(StudentActivityRun.objects.count(), 1)
        self.assertEqual(StudentRunStartRequest.objects.count(), 2)

    def test_clave_global_compartida_por_actividades_distintas_solo_reserva_una(self):
        other, _ = self.publication("ordenar")
        key = uuid4()
        results = self.concurrent_starts([
            {"request_key": key}, {"request_key": key, "activity_id": other.pk},
        ])
        self.assertEqual(sum(isinstance(result, tuple) for result in results), 1)
        self.assertIn("start_request_conflict", results)
        self.assertEqual(StudentActivityRun.objects.count(), 1)
        self.assertEqual(StudentRunStartRequest.objects.count(), 1)

    def test_rollback_revierte_ejecucion_y_reserva_de_clave(self):
        key = uuid4()
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.start(request_key=key)
                raise RuntimeError("Fallo ficticio para verificar atomicidad")
        connection.close()
        self.assertFalse(StudentActivityRun.objects.exists())
        self.assertFalse(StudentRunStartRequest.objects.exists())
        run, created = self.start(request_key=key)
        self.assertTrue(created)
        self.assertEqual(run.start_request_key, key)
