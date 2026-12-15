import json
from datetime import timedelta
from unittest.mock import Mock, patch
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.core.exceptions import ValidationError
from django.http import Http404
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from adaptations.models import GeminiRequest
from adaptations.services.gemini import ProviderFailure
from learning.access import visible_runs
from learning.models import LearningAnalysis
from learning.provider import SimulatedLearningProvider
from learning.reports import update_report
from learning.worker import process_analysis
from .test_analysis_pipeline import PipelineFixture


@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False)
class TeacherReportTests(PipelineFixture):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.teacher)

    def url(self, report, action="analysis_status"):
        return reverse("learning:" + action, args=[report.pk])

    def draft(self):
        report, job = self.report_with_answers()
        process_analysis(job.pk, provider=SimulatedLearningProvider())
        report.refresh_from_db()
        return report, job

    def failed(self):
        report, job = self.report_with_answers()
        process_analysis(job.pk, provider=Mock(generate=Mock(side_effect=ProviderFailure("network_error", unknown=True))))
        report.refresh_from_db()
        return report, job

    def test_historial_distingue_registros_de_la_misma_actividad(self):
        self.draft()
        response = self.client.get(reverse("learning:student_history", args=[self.student.pk]))
        self.assertContains(response, "Registro 1")
        self.assertContains(response, "Registro 2")

    def test_listado_muestra_metricas_canonicas_sin_consultas_por_cada_evento(self):
        from django.core.paginator import Paginator
        from learning.views import _result_rows
        from learning.metrics import run_metrics
        self.draft()
        page = Paginator(visible_runs(self.teacher).select_related('student', 'activity'), 25).page(1)
        page.paginator.count  # La paginación ya cuenta las filas antes de prepararlas.
        with self.assertNumQueries(2):
            rows = _result_rows(page)
        for row in rows:
            self.assertEqual(row['metrics'], run_metrics(row['run']))
        response = self.client.get(reverse('learning:results'))
        self.assertContains(response, 'Ver intentos y apoyos')
        self.assertContains(response, 'No se conserva la opción elegida')
        self.assertEqual(response.context['rows'][0]['metrics'], rows[0]['metrics'])

    def test_sin_respuestas_no_presenta_una_fraccion_cero_de_cero_como_nota(self):
        response = self.client.get(reverse('learning:student_history', args=[self.student.pk]))
        self.assertContains(response, 'Sin respuestas todavía')
        self.assertNotContains(response, 'de 0 respondidas')
        self.assertNotContains(response, 'NaN')

    def test_informe_separa_metricas_interpretacion_y_revision_con_enlaces_validos(self):
        from accounts.tests.test_accessibility import Markup
        report, _ = self.draft()
        response = self.client.get(self.url(report))
        for text in ('Resultados registrados', 'Interpretación propuesta por IA', 'Evidencias del informe',
                     'Revisión docente', 'Detalles técnicos del informe'):
            self.assertContains(response, text)
        nodes = Markup(response.content.decode()).nodes
        identifiers = [attrs['id'] for _, attrs in nodes if 'id' in attrs]
        self.assertEqual(len(identifiers), len(set(identifiers)))
        for _, attrs in nodes:
            if attrs.get('href', '').startswith('#'):
                self.assertIn(attrs['href'][1:], identifiers)
        self.assertContains(response, 'Marcar interpretación como revisada')
        report.refresh_from_db()
        self.assertEqual(report.status, 'draft')

    def test_historial_y_narrativa_con_evidencias_y_metricas_canonicas(self):
        report, _ = self.draft()
        response = self.client.get(reverse("learning:results"))
        self.assertContains(response, self.student.email)
        response = self.client.get(reverse("learning:student_history", args=[self.student.pk]))
        self.assertContains(response, "Aciertos al primer intento")
        response = self.client.get(self.url(report))
        self.assertContains(response, report.content["summary"])
        self.assertContains(response, 'href="#evidence-r1"')
        self.assertContains(response, "Pendiente de revisión")
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertEqual(response.context["metrics"]["units_answered"], 1)

    def test_otro_docente_no_ve_historial_informe_ni_acciones(self):
        report, _ = self.draft()
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(reverse("learning:results")), self.student.email)
        self.assertEqual(self.client.get(reverse("learning:student_history", args=[self.student.pk])).status_code, 404)
        for action in ("analysis_status", "review_analysis", "retry_analysis"):
            response = self.client.get(self.url(report)) if action == "analysis_status" else self.client.post(self.url(report, action), {"revision": 1, "confirmed": True})
            self.assertEqual(response.status_code, 404)

    def test_estudiante_rechazado_y_administrador_autorizado(self):
        report, _ = self.draft()
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.url(report)).status_code, 403)
        self.assertEqual(self.client.get(reverse("learning:results")).status_code, 403)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(self.url(report)), report.content["summary"])
        response = self.client.post(self.url(report, "review_analysis"), {"revision": 1, "confirmed": True})
        self.assertEqual(response.status_code, 302)
        report.refresh_from_db()
        self.assertEqual(report.reviewed_by, self.admin)

    def test_revocar_evidencia_oculta_toda_la_narrativa_y_bloquea_revision(self):
        activity, _ = self.publication()
        self.completed_run(activity=activity)
        report, _ = self.draft()
        activity.students.clear()
        self.assertEqual(self.client.get(self.url(report)).status_code, 404)
        self.assertEqual(self.client.post(self.url(report, "review_analysis"), {"revision": 1, "confirmed": True}).status_code, 404)
        # Los resultados que siguen autorizados conservan su acceso.
        self.assertEqual(self.client.get(reverse("learning:student_history", args=[self.student.pk])).status_code, 200)

    def test_permisos_vigentes_incluso_con_usuario_en_memoria(self):
        report, _ = self.draft()
        self.teacher.groups.clear()
        self.assertFalse(visible_runs(self.teacher).exists())
        with self.assertRaises(Http404):
            update_report(user=self.teacher, analysis_id=report.pk, revision=1)

    def test_estudiante_sin_verificacion_y_asignacion_no_aparece(self):
        EmailAddress.objects.filter(user=self.student).update(verified=False)
        self.assertFalse(visible_runs(self.teacher).exists())
        EmailAddress.objects.filter(user=self.student).update(verified=True)
        self.activity.students.clear()
        self.assertFalse(visible_runs(self.teacher).exists())

    def test_revision_humana_no_cambia_evidencias_resultados_ni_actividad(self):
        report, _ = self.draft()
        snapshot, expiry, cutoff = report.evidence_snapshot, report.expires_at, report.cutoff_at
        events = report.trigger_run.events.count()
        for _ in range(2):
            self.assertEqual(self.client.post(self.url(report, "review_analysis"), {"revision": 1, "confirmed": True}).status_code, 302)
        report.refresh_from_db()
        self.assertEqual((report.status, report.reviewed_by), ("reviewed", self.teacher))
        self.assertEqual((report.evidence_snapshot, report.expires_at, report.cutoff_at), (snapshot, expiry, cutoff))
        self.assertEqual(report.trigger_run.events.count(), events)
        self.activity.refresh_from_db()
        self.assertTrue(self.activity.is_active)

    def test_acciones_requieren_post_csrf_y_confirmacion(self):
        report, _ = self.draft()
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.teacher)
        for action in ("review_analysis", "retry_analysis"):
            self.assertEqual(self.client.get(self.url(report, action)).status_code, 405)
            self.assertEqual(csrf_client.post(self.url(report, action), {"revision": 1, "confirmed": True}).status_code, 403)
        self.assertEqual(self.client.post(self.url(report, "review_analysis"), {"revision": 1}).status_code, 400)
        report.refresh_from_db()
        self.assertEqual(report.status, "draft")
        # El token que entrega el formulario permite confirmar la revisión.
        csrf_client.get(self.url(report))
        response = csrf_client.post(self.url(report, "review_analysis"), {"revision": 1, "confirmed": True,
            "csrfmiddlewaretoken": csrf_client.cookies["csrftoken"].value})
        self.assertEqual(response.status_code, 302)

    def test_reintento_explicito_atomico_idempotente_y_sin_llamada(self):
        report, old = self.failed()
        snapshot, cutoff, expiry = report.evidence_snapshot, report.cutoff_at, report.expires_at
        key = uuid4()
        with patch("google.genai.Client", side_effect=AssertionError("No llamar en el POST")):
            for _ in range(2):
                response = self.client.post(self.url(report, "retry_analysis"), {"revision": 1, "confirmed": True, "request_key": key})
                self.assertEqual(response.status_code, 302)
        report.refresh_from_db(); old.refresh_from_db()
        self.assertEqual((report.status, report.revision, old.status), ("pending", 2, "unknown"))
        self.assertEqual((report.evidence_snapshot, report.cutoff_at, report.expires_at), (snapshot, cutoff, expiry))
        self.assertEqual(report.gemini_requests.count(), 2)
        self.assertIsNone(report.gemini_requests.get(analysis_revision=2).started_at)

    def test_conflicto_no_encola_dos_reintentos_ni_sobrescribe(self):
        report, _ = self.failed()
        update_report(user=self.teacher, analysis_id=report.pk, revision=1, retry_key=uuid4())
        response = self.client.post(self.url(report, "retry_analysis"), {"revision": 1, "confirmed": True, "request_key": uuid4()})
        self.assertEqual(response.status_code, 409)
        self.assertContains(response, "El informe cambió", status_code=409)
        self.assertEqual(report.gemini_requests.count(), 2)

    def test_no_reintenta_pendiente_generado_revisado_ni_insuficiente(self):
        report, _ = self.draft()
        for state in ("pending", "draft", "reviewed", "insufficient_data"):
            LearningAnalysis.objects.filter(pk=report.pk).update(status=state,
                reviewed_by=self.teacher if state == "reviewed" else None,
                reviewed_at=timezone.now() if state == "reviewed" else None)
            with self.assertRaises(ValidationError):
                update_report(user=self.teacher, analysis_id=report.pk, revision=1, retry_key=uuid4())
        self.assertEqual(report.gemini_requests.count(), 1)

    def test_fallo_reserva_revierte_revision_y_conserva_error(self):
        report, _ = self.failed()
        with patch.object(GeminiRequest.objects, "create", side_effect=ValidationError("Reserva rechazada")):
            with self.assertRaises(ValidationError):
                update_report(user=self.teacher, analysis_id=report.pk, revision=1, retry_key=uuid4())
        report.refresh_from_db()
        self.assertEqual((report.revision, report.status, report.gemini_requests.count()), (1, "error", 1))

    def test_caducidad_impide_historial_revision_y_reintento(self):
        report, _ = self.failed()
        session = self.client.session
        session.set_expiry(365 * 86400)
        session.save()
        with patch("django.utils.timezone.now", return_value=report.expires_at + timedelta(seconds=1)):
            self.assertEqual(self.client.get(self.url(report)).status_code, 404)
            with self.assertRaises(Http404):
                update_report(user=self.teacher, analysis_id=report.pk, revision=1, retry_key=uuid4())

    def test_proveedor_simulado_recibe_proyeccion_sin_identidades_tras_reintento(self):
        report, _ = self.failed()
        update_report(user=self.teacher, analysis_id=report.pk, revision=1, retry_key=uuid4())
        provider = Mock(wraps=SimulatedLearningProvider())
        process_analysis(report.gemini_requests.get(analysis_revision=2).pk, provider=provider)
        projection = json.dumps(provider.generate.call_args.args[0])
        for private in (self.student.email, self.teacher.email, str(report.pk), str(report.trigger_run_id),
                str(self.activity.pk), "student_id", "run_id", report.cutoff_at.isoformat()):
            self.assertNotIn(private, projection)
        report.refresh_from_db()
        self.assertEqual(report.status, "draft")

    def test_paginacion_acotada_y_escape_de_texto(self):
        report, _ = self.draft()
        from activities.models import Activity
        Activity.objects.filter(pk=self.activity.pk).update(title='<img src=x onerror="alert(1)">')
        response = self.client.get(self.url(report))
        self.assertNotContains(response, '<img src=x')
        self.assertContains(response, '&lt;img')
        response = self.client.get(reverse("learning:results"), {"page": "no-valida"})
        self.assertEqual(response.context["page"].paginator.per_page, 25)
