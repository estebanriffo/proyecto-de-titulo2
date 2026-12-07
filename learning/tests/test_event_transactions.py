from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, transaction
from django.utils import timezone

from learning.models import StudentActivityRun, StudentInteractionEvent
from learning.services import record_interaction_event

from .fixtures import RunTransactionFixture


class StudentEventTransactionTests(RunTransactionFixture):
    def setUp(self):
        super().setUp()
        self.run, _ = self.start()
        self.unit_key = self.run.unit_manifest[0]["unit_key"]

    def record(self, **overrides):
        data = {
            "request": self.request(), "run_id": self.run.pk, "event_id": uuid4(),
            "unit_key": self.unit_key, "kind": "answer", "evaluated_correctness": False,
        }
        data.update(overrides)
        return record_interaction_event(**data)

    def concurrent_events(self, jobs):
        barrier = Barrier(len(jobs), timeout=15)

        def record(job):
            close_old_connections()
            try:
                barrier.wait()
                try:
                    event, created = self.record(**job)
                except ValidationError as error:
                    return error.code
                return event.pk, created, event.sequence, event.is_correct
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
            return list(executor.map(record, jobs))

    def test_eventos_distintos_simultaneos_tienen_orden_contiguo(self):
        results = self.concurrent_events([{}, {}, {}, {}])
        self.assertCountEqual([result[2] for result in results], [1, 2, 3, 4])
        self.assertTrue(all(result[1] for result in results))
        self.run.refresh_from_db()
        self.assertEqual(self.run.last_event_sequence, 4)
        self.assertEqual(self.run.events.count(), 4)

    def test_uuid_simultaneo_se_registra_una_vez_y_devuelve_resultado_original(self):
        key = uuid4()
        results = self.concurrent_events([
            {"event_id": key, "evaluated_correctness": False},
            {"event_id": key, "evaluated_correctness": True},
        ])
        self.assertEqual(results[0][0], results[1][0])
        self.assertCountEqual([result[1] for result in results], [True, False])
        self.assertEqual(results[0][3], results[1][3])
        self.assertEqual([result[2] for result in results], [1, 1])
        self.run.refresh_from_db()
        self.assertEqual(self.run.last_event_sequence, 1)
        self.assertEqual(self.run.events.count(), 1)

    def test_uuid_simultaneo_para_ejecuciones_distintas_rechaza_una_sin_mover_su_cursor(self):
        activity, _ = self.publication()
        other, _ = self.start(activity_id=activity.pk)
        key = uuid4()
        results = self.concurrent_events([{"event_id": key}, {"event_id": key, "run_id": other.pk}])
        self.assertEqual(sum(isinstance(result, tuple) for result in results), 1)
        self.assertIn("event_request_conflict", results)
        self.run.refresh_from_db()
        other.refresh_from_db()
        self.assertCountEqual([self.run.last_event_sequence, other.last_event_sequence], [0, 1])
        self.assertEqual(StudentInteractionEvent.objects.count(), 1)

    def test_rollback_externo_revierte_evento_y_cursor_y_permite_reintentar_uuid(self):
        key = uuid4()
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.record(event_id=key)
                raise RuntimeError("Fallo ficticio de la operación completa")
        connection.close()
        self.assertFalse(StudentInteractionEvent.objects.exists())
        self.run.refresh_from_db()
        self.assertEqual(self.run.last_event_sequence, 0)
        event, created = self.record(event_id=key)
        self.assertTrue(created)
        self.assertEqual(event.sequence, 1)

    def test_evento_y_cierre_concurrentes_respetan_el_bloqueo_de_la_ejecucion(self):
        barrier = Barrier(2, timeout=15)

        def append():
            close_old_connections()
            try:
                barrier.wait()
                try:
                    self.record()
                except ValidationError as error:
                    return error.code
                return "accepted"
            finally:
                connection.close()

        def close():
            close_old_connections()
            try:
                barrier.wait()
                with transaction.atomic():
                    run = StudentActivityRun.objects.select_for_update().get(pk=self.run.pk)
                    run.status, run.completed_at = "completed", timezone.now()
                    run.save(update_fields=["status", "completed_at"])
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            event = executor.submit(append)
            closing = executor.submit(close)
            result = event.result()
            closing.result()
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, "completed")
        self.assertIn(result, ["accepted", "run_closed"])
        expected = 1 if result == "accepted" else 0
        self.assertEqual(self.run.last_event_sequence, expected)
        self.assertEqual(self.run.events.count(), expected)
        if expected:
            self.assertLessEqual(self.run.events.get().created_at, self.run.completed_at)
