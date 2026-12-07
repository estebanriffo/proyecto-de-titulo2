from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from django.db import close_old_connections, connection
from learning.models import StudentActivityRun
from learning.retention import purge_learning_data
from .fixtures import RunTransactionFixture


class RetentionTransactionTests(RunTransactionFixture):
    def test_dos_limpiezas_no_duplican_borrados_ni_fallan(self):
        run, _ = self.start()
        shift = timedelta(days=91)
        StudentActivityRun.objects.filter(pk=run.pk).update(created_at=run.created_at-shift, expires_at=run.expires_at-shift)
        barrier = Barrier(2, timeout=15)
        def execute(index):
            close_old_connections()
            try:
                barrier.wait()
                return purge_learning_data(batch_size=1)
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(execute, range(2)))
        self.assertEqual(sum(result["runs"] for result in results), 1)
        self.assertEqual(sum(result["start_requests"] for result in results), 1)
        self.assertFalse(StudentActivityRun.objects.filter(pk=run.pk).exists())
