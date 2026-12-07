from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import Mock
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from adaptations.models import GeminiRequest
from adaptations.services.gemini import ProviderFailure
from learning.models import LearningAnalysis
from learning.provider import SimulatedLearningProvider
from learning.reports import update_report
from learning.services import submit_answer, finish_run
from learning.worker import process_analysis
from .fixtures import RunTransactionFixture


@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False)
class ReportTransactionTests(RunTransactionFixture):
    def report(self, provider):
        run, _ = self.start()
        submit_answer(request=self.request(), activity_id=self.activity.pk, run_id=run.pk,
            event_id=uuid4(), item_id="ejercicio_1", element_id="oveja", selection="animales")
        finish_run(request=self.request(), activity_id=self.activity.pk, run_id=run.pk)
        report = LearningAnalysis.objects.get(trigger_run=run)
        job = report.gemini_requests.get()
        if provider:
            process_analysis(job.pk, provider=provider)
        return report, job

    def parallel(self, action):
        barrier = Barrier(2, timeout=15)
        clients = [Client(), Client()]
        for client in clients:
            client.force_login(self.teacher)
        def execute(index):
            close_old_connections()
            try:
                barrier.wait()
                return action(clients[index], index)
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as executor:
            return list(executor.map(execute, range(2)))

    def test_dos_post_concurrentes_reservan_una_sola_revision(self):
        report, _ = self.report(Mock(generate=Mock(side_effect=ProviderFailure("network_error", unknown=True))))
        url = reverse("learning:retry_analysis", args=[report.pk])
        statuses = self.parallel(lambda client, index: client.post(url,
            {"revision": 1, "request_key": uuid4(), "confirmed": True}).status_code)
        self.assertCountEqual(statuses, [302, 409])
        report.refresh_from_db()
        self.assertEqual(report.revision, 2)
        self.assertEqual(report.gemini_requests.count(), 2)

    def test_reenvio_simultaneo_con_misma_clave_es_idempotente(self):
        report, _ = self.report(Mock(generate=Mock(side_effect=ProviderFailure("network_error", unknown=True))))
        url, key = reverse("learning:retry_analysis", args=[report.pk]), uuid4()
        statuses = self.parallel(lambda client, index: client.post(url,
            {"revision": 1, "request_key": key, "confirmed": True}).status_code)
        self.assertEqual(statuses, [302, 302])
        self.assertEqual(report.gemini_requests.count(), 2)

    def test_dos_revisiones_humanas_no_sobrescriben_confirmacion(self):
        report, _ = self.report(SimulatedLearningProvider())
        url = reverse("learning:review_analysis", args=[report.pk])
        self.assertEqual(self.parallel(lambda client, index: client.post(url,
            {"revision": 1, "confirmed": True}).status_code), [302, 302])
        report.refresh_from_db()
        self.assertEqual((report.status, report.reviewed_by_id), ("reviewed", self.teacher.pk))

    def test_respuesta_anterior_no_sustituye_revision_reintentada(self):
        report, job = self.report(None)
        def late(projection):
            GeminiRequest.objects.filter(pk=job.pk).update(lease_expires_at=timezone.now()-timedelta(seconds=1))
            update_report(user=self.teacher, analysis_id=report.pk, revision=1, retry_key=uuid4())
            return SimulatedLearningProvider().generate(projection)
        self.assertEqual(process_analysis(job.pk, provider=Mock(generate=late)), "unknown")
        report.refresh_from_db()
        self.assertEqual((report.status, report.revision, report.content), ("pending", 2, {}))
        new = report.gemini_requests.get(analysis_revision=2)
        self.assertEqual(process_analysis(new.pk, provider=SimulatedLearningProvider()), "succeeded")
        report.refresh_from_db()
        self.assertEqual((report.status, report.revision), ("draft", 2))
