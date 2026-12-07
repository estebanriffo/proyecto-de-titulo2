from datetime import timedelta
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.migrations.loader import MigrationLoader
from django.db import connection
from django.utils import timezone

from adaptations.models import ActivityAdaptation, GeminiRequest
from learning.tests.test_analyses import AnalysisFixture
from adaptations.services.generation import reserve_request


class GeminiRequestTests(AnalysisFixture):
    def setUp(self):
        super().setUp()
        self.adaptation = ActivityAdaptation.objects.create(
            owner=self.teacher, source=self.original, activity_type="clasificar",
            learning_objective="Agrupar animales.", educational_level="Básico",
        )
        self.report = self.analysis()

    def adaptation_request(self, **overrides):
        data = {"requested_by": self.teacher, "purpose": "adaptation", "adaptation": self.adaptation}
        data.update(overrides)
        return GeminiRequest.objects.create(**data)

    def test_destinos_comparten_registro_y_clave_global(self):
        first = self.adaptation_request()
        second = GeminiRequest.objects.create(requested_by=self.teacher, purpose="analysis", analysis=self.report, analysis_revision=1)
        self.assertEqual(GeminiRequest.objects.count(), 2)
        self.assertEqual(second.status, "pending")
        with self.assertRaises(ValidationError):
            GeminiRequest.objects.create(requested_by=self.teacher, purpose="analysis", analysis=self.report, analysis_revision=1, request_key=first.request_key)
        duplicate = GeminiRequest(requested_by=self.teacher, purpose="analysis", analysis=self.report,
                                  analysis_revision=2, request_key=first.request_key)
        with self.assertRaises(IntegrityError), transaction.atomic():
            GeminiRequest.objects.bulk_create([duplicate])

    def test_exactamente_un_destino_y_revision_actual(self):
        for values in ({"adaptation": None}, {"analysis": self.report, "analysis_revision": 1},
                       {"analysis_revision": 1}, {"requested_by": self.other}, {"requested_by": self.student}):
            with self.subTest(values=tuple(values)), self.assertRaises(ValidationError):
                self.adaptation_request(**values)
        with self.assertRaises(ValidationError):
            GeminiRequest.objects.create(requested_by=self.teacher, purpose="analysis", analysis=self.report, analysis_revision=2)

    def test_unica_reserva_por_adaptacion_y_revision_de_informe(self):
        self.adaptation_request()
        with self.assertRaises(ValidationError):
            self.adaptation_request()
        GeminiRequest.objects.create(requested_by=self.teacher, purpose="analysis", analysis=self.report, analysis_revision=1)
        with self.assertRaises(ValidationError):
            GeminiRequest.objects.create(requested_by=self.teacher, purpose="analysis", analysis=self.report, analysis_revision=1)

    def test_estado_reserva_traza_y_terminal_inmutable(self):
        request = self.adaptation_request()
        request.status = "processing"
        with self.assertRaises(ValidationError):
            request.save()
        request.started_at = timezone.now()
        request.lease_expires_at = request.started_at + timedelta(seconds=120)
        request.save()
        request.status, request.finished_at = "succeeded", timezone.now()
        request.input_tokens, request.output_tokens = 10, 20
        request.save()
        request.status = "pending"
        with self.assertRaises(ValidationError):
            request.save()

    def test_destino_inmutable_y_restricciones_db(self):
        request = self.adaptation_request()
        request.request_key = uuid4()
        with self.assertRaises(ValidationError):
            request.save()
        for values in ({"purpose": "otro"}, {"adaptation": None}, {"analysis_revision": 0}, {"status": "otro"}):
            with self.subTest(values=tuple(values)), self.assertRaises(IntegrityError), transaction.atomic():
                GeminiRequest.objects.filter(pk=request.pk).update(**values)

    def test_migraciones_sin_ciclos_y_sin_cliente_real(self):
        MigrationLoader(connection).graph.ensure_not_cyclic()
        self.assertEqual(self.adaptation_request().status, "pending")

    def test_adaptacion_y_analisis_comparten_exclusion_y_consumo(self):
        first = self.adaptation_request()
        second = GeminiRequest.objects.create(requested_by=self.teacher, purpose="analysis", analysis=self.report, analysis_revision=1)
        first, claimed = reserve_request(first.pk)
        self.assertTrue(claimed)
        second, claimed = reserve_request(second.pk)
        self.assertFalse(claimed)
        self.assertEqual(second.error_code, "busy")
        first.status, first.finished_at = "error", timezone.now()
        first.save()
        from django.test import override_settings
        with override_settings(GEMINI_REQUESTS_PER_MINUTE=1):
            second, claimed = reserve_request(second.pk)
        self.assertFalse(claimed)
        self.assertEqual(second.error_code, "quota_reached")
