from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, transaction

from learning.hints import hint_states
from learning.services import finish_run, record_interaction_event, request_hint
from .fixtures import RunTransactionFixture


class HintTransactionTests(RunTransactionFixture):
    def setUp(self):
        super().setUp()
        self.activity, self.adaptation = self.publication(
            supports={**self.adaptation.supports, "graded_hints": True},
            hints=["Observa el ejemplo.", "Busca una característica."],
        )
        self.run, _ = self.start()
        self.unit = self.run.unit_manifest[0]["unit_key"]

    def answer(self):
        return record_interaction_event(request=self.request(), run_id=self.run.pk,
            event_id=uuid4(), unit_key=self.unit, kind="answer", evaluated_correctness=False)

    def hint(self, key=None):
        return request_hint(request=self.request(), activity_id=self.activity.pk,
            run_id=self.run.pk, event_id=key or uuid4(), unit_key=self.unit, hint_index=0)

    def parallel(self, *jobs):
        barrier = Barrier(len(jobs), timeout=15)

        def execute(job):
            close_old_connections()
            try:
                barrier.wait()
                try:
                    return job()
                except ValidationError as error:
                    return error.code
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
            return list(executor.map(execute, jobs))

    def test_tercer_error_y_pista_concurrentes_respetan_el_orden_del_bloqueo(self):
        self.answer()
        self.answer()
        key = uuid4()
        _, result = self.parallel(self.answer, lambda: self.hint(key))
        self.assertTrue(isinstance(result, dict) or result == "hint_locked")
        if isinstance(result, dict):
            hint_event = self.run.events.get(kind="hint")
            self.assertEqual(hint_event.sequence, 4)
        self.assertEqual(self.hint(key)["hint"], "Observa el ejemplo.")
        self.assertEqual(self.run.events.count(), 4)

    def test_dos_claves_para_la_misma_pista_registran_una_sola_consulta(self):
        for _ in range(3):
            self.answer()
        results = self.parallel(self.hint, self.hint)
        self.assertEqual(sum(isinstance(result, dict) for result in results), 1)
        self.assertIn("hint_progress_conflict", results)
        self.assertEqual(self.run.events.filter(kind="hint").count(), 1)

    def test_misma_clave_concurrente_devuelve_la_pista_original(self):
        for _ in range(3):
            self.answer()
        key = uuid4()
        results = self.parallel(lambda: self.hint(key), lambda: self.hint(key))
        self.assertCountEqual([result["created"] for result in results], [True, False])
        self.assertEqual(results[0]["event_id"], results[1]["event_id"])
        self.assertEqual(self.run.events.filter(kind="hint").count(), 1)

    def test_cierre_y_pista_concurrentes_no_registran_eventos_despues_del_cierre(self):
        for _ in range(3):
            self.answer()
        result, _ = self.parallel(self.hint, lambda: finish_run(
            request=self.request(), activity_id=self.activity.pk, run_id=self.run.pk))
        self.assertTrue(isinstance(result, dict) or result == "run_closed")
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, "completed")
        self.assertEqual(self.run.events.filter(kind="hint").count(), int(isinstance(result, dict)))
        for event in self.run.events.filter(kind="hint"):
            self.assertLessEqual(event.created_at, self.run.completed_at)

    def test_rollback_no_consume_la_pista_y_puede_reintentarse(self):
        for _ in range(3):
            self.answer()
        key = uuid4()
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.hint(key)
                raise RuntimeError("Fallo ficticio")
        self.assertEqual(hint_states(self.run)[0]["next_hint_index"], 0)
        self.assertTrue(self.hint(key)["created"])
