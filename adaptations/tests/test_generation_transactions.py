from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4
from unittest.mock import Mock

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.db import close_old_connections, connection, transaction
from django.test import override_settings

from adaptations.models import ActivityAdaptation, GeminiRequest
from adaptations.services.generation import prepare_adaptation, reserve_request, generate_adaptation
from adaptations.services.gemini import SimulatedProvider
from .test_source_transactions import SourceTransactionFixture
from .test_adaptable_packages import PackageFixture
from .test_generation import configuration


@override_settings(ADAPTATION_ALLOW_SIMULATED_PROVIDER=True)
class GenerationTransactionTests(PackageFixture, SourceTransactionFixture):
    def setUp(self):
        super().setUp()
        self.prepare_registry()
        self.owner.groups.add(Group.objects.get_or_create(name="docente")[0])
        EmailAddress.objects.create(user=self.owner, email=self.owner.email, primary=True, verified=True)
        self.original = self.source()

    def job(self, key=None):
        return prepare_adaptation(user=self.owner, source=self.original, configuration=configuration(),
            request_key=key or uuid4(), simulated=True)

    def race(self, operation):
        barrier = Barrier(2, timeout=15)
        def run(index):
            close_old_connections()
            try:
                barrier.wait()
                return operation(index)
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as executor:
            return list(executor.map(run, range(2)))

    def test_preparaciones_concurrentes_con_misma_clave_devuelven_la_misma_solicitud(self):
        key = uuid4()
        ids = self.race(lambda _: self.job(key).pk)
        self.assertEqual(ids[0], ids[1])
        self.assertEqual(GeminiRequest.objects.count(), 1)
        self.assertEqual(ActivityAdaptation.objects.count(), 1)

    def test_dos_reservas_concurrentes_de_una_solicitud_solo_inician_una(self):
        job = self.job()
        results = self.race(lambda _: reserve_request(job.pk)[1])
        self.assertCountEqual(results, [True, False])

    def test_dos_solicitudes_del_mismo_docente_no_inician_a_la_vez(self):
        jobs = [self.job(), self.job()]
        results = self.race(lambda index: reserve_request(jobs[index].pk)[1])
        self.assertCountEqual(results, [True, False])
        self.assertEqual(GeminiRequest.objects.filter(status="processing").count(), 1)

    def test_la_llamada_se_realiza_en_autocommit_y_no_mantiene_bloqueada_la_cuenta(self):
        job = self.job()
        def generate(config):
            self.assertTrue(connection.get_autocommit())
            def lock_account():
                close_old_connections()
                try:
                    with transaction.atomic():
                        type(self.owner).objects.select_for_update(nowait=True).get(pk=self.owner.pk)
                    return True
                finally:
                    connection.close()
            with ThreadPoolExecutor(max_workers=1) as executor:
                self.assertTrue(executor.submit(lock_account).result(timeout=15))
            return SimulatedProvider().generate(config)
        result, _ = generate_adaptation(job.pk, user=self.owner, provider=Mock(generate=generate))
        self.assertEqual(result.status, "succeeded")

    def test_reserva_y_borrador_se_revierten_juntos(self):
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.job()
                raise RuntimeError("Fallo técnico ficticio")
        self.assertFalse(ActivityAdaptation.objects.exists())
        self.assertFalse(GeminiRequest.objects.exists())
