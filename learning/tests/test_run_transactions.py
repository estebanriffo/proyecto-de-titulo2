from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, local
from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import OperationalError, close_old_connections, connection, transaction
from django.utils import timezone

from learning.models import StudentActivityRun, StudentRunStartRequest

from .fixtures import RunTransactionFixture


class StudentRunTransactionTests(RunTransactionFixture):
    def test_alumnos_distintos_pueden_leer_la_misma_publicacion_simultaneamente(self):
        from accounts.models import User
        from allauth.account.models import EmailAddress
        from django.contrib.auth.models import Group
        from learning.models import published_snapshot
        other = User.objects.create_user("otra.ejecucion@aprendo.example")
        other.groups.add(Group.objects.get(name="estudiante"))
        EmailAddress.objects.create(user=other, email=other.email, primary=True, verified=True)
        self.activity.students.add(other)
        barrier = Barrier(2, timeout=10)
        seen = local()
        def snapshot(*args, **kwargs):
            if not getattr(seen, "entered", False):
                seen.entered = True
                barrier.wait()
            return published_snapshot(*args, **kwargs)
        with patch("learning.models.published_snapshot", side_effect=snapshot):
            results = self.concurrent_starts([{}, {"request": self.request(other)}])
        self.assertTrue(all(result[1] for result in results))
        self.assertEqual(StudentActivityRun.objects.count(), 2)

    def test_lectura_compartida_sigue_bloqueando_desactivar_la_publicacion(self):
        from activities.models import Activity
        def deactivate():
            close_old_connections()
            try:
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute("SET LOCAL lock_timeout = '300ms'")
                    Activity.objects.filter(pk=self.activity.pk).update(is_active=False)
            finally:
                connection.close()
        with transaction.atomic():
            self.start()
            with ThreadPoolExecutor(max_workers=1) as executor:
                with self.assertRaises(OperationalError):
                    executor.submit(deactivate).result(timeout=10)
        self.activity.refresh_from_db()
        self.assertTrue(self.activity.is_active)
        Activity.objects.filter(pk=self.activity.pk).update(is_active=False)
        self.activity.refresh_from_db()
        self.assertFalse(self.activity.is_active)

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
        results = self.concurrent_starts([
            {"request_key": keys[0]},
            {"request_key": keys[1], "activity_id": str(self.activity.pk).upper()},
        ])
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
