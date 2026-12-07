from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import RestrictedError
from django.test import override_settings
from django.utils import timezone

from accounts.models import User
from learning.access import visible_analyses
from learning.models import LearningAnalysis, LearningAnalysisEvidence, StudentActivityRun

from .fixtures import RunFixture


class AnalysisFixture(RunFixture):
    def completed_run(self, activity=None, student=None):
        student = student or self.student
        run, _ = self.start(request=self.request(student), activity_id=(activity or self.activity).pk)
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        return run

    def setUp(self):
        super().setUp()
        self.history = self.completed_run()
        self.trigger = self.completed_run()

    def analysis(self, **overrides):
        values = {"trigger_run": self.trigger}
        values.update(overrides)
        return LearningAnalysis.objects.create(**values)

    def attach_history(self, analysis):
        return LearningAnalysisEvidence.objects.create(analysis=analysis, run=self.history)

    def generated(self):
        analysis = self.analysis()
        analysis.evidence_snapshot = {"projection": {"evidence_refs": ["r1"], "runs_count": 1}}
        analysis.content = {"schema_version": "aprendo.learning-analysis.v1", "summary": "Interpretación ficticia para probar los campos del modelo.",
            "observations": [], "strengths": [], "observed_difficulties": [], "suggestions": [], "limitations": ["Muestra ficticia limitada."]}
        analysis.generated_at, analysis.status = timezone.now(), "draft"
        analysis.save()
        return analysis


class LearningAnalysisModelTests(AnalysisFixture):
    def test_pendiente_deriva_identidad_fecha_y_evidencia_sin_gemini(self):
        with patch("google.genai.Client", side_effect=AssertionError("No debe llamar al proveedor")):
            analysis = self.analysis()
        analysis.refresh_from_db()
        self.assertEqual(analysis.owner_id, self.teacher.pk)
        self.assertEqual(analysis.student_id, self.student.pk)
        self.assertEqual(analysis.cutoff_at, self.trigger.completed_at)
        self.assertEqual(analysis.expires_at, self.trigger.expires_at)
        self.assertEqual(analysis.status, "pending")
        self.assertEqual(analysis.revision, 1)
        self.assertEqual(analysis.prompt_version, "learning-analysis-v1")
        self.assertEqual(analysis.content, {})
        self.assertEqual(list(analysis.source_runs.all()), [self.trigger])

    def test_referencia_unica_tambien_en_postgresql(self):
        analysis = self.analysis()
        with self.assertRaises(ValidationError):
            self.analysis()
        duplicate = deepcopy(analysis)
        duplicate.pk = uuid4()
        with self.assertRaises(IntegrityError), transaction.atomic():
            LearningAnalysis.objects.bulk_create([duplicate])

    def test_rechaza_ejecucion_abierta_abandonada_vencida_y_no_existente(self):
        opened, _ = self.start()
        with self.assertRaises(ValidationError):
            self.analysis(trigger_run=opened)
        opened.status = "abandoned"
        opened.save(update_fields=["status"])
        with self.assertRaises(ValidationError):
            self.analysis(trigger_run=opened)
        with self.assertRaises(ValidationError):
            self.analysis(trigger_run_id=uuid4())
        with patch("learning.models.timezone.now", return_value=self.trigger.expires_at):
            with self.assertRaises(ValidationError):
                self.analysis()
        self.assertFalse(LearningAnalysis.objects.exists())

    def test_no_acepta_otro_estudiante_docente_ni_revision_inicial(self):
        for values in ({"student": self.other}, {"owner": self.other}, {"owner": self.admin},
                       {"revision": 2}, {"status": "processing"}):
            with self.subTest(fields=tuple(values)), self.assertRaises(ValidationError):
                self.analysis(**values)

    def test_json_limitado_y_codigos_de_error_sin_detalles_privados(self):
        for values in ({"content": []}, {"content": {"x": "á" * (32 * 1024)}},
                       {"evidence_snapshot": {"x": float("nan")}},
                       {"evidence_snapshot": {"x": "a" * (256 * 1024)}},
                       {"error_code": "mensaje privado con espacios"}):
            with self.subTest(fields=tuple(values)), self.assertRaises(ValidationError):
                self.analysis(**values)

    def test_estados_revision_y_coherencia_de_fechas_se_restringen_en_postgresql(self):
        analysis = self.analysis()
        for values in (
            {"status": "otro"}, {"revision": 0}, {"cutoff_at": analysis.created_at + timedelta(days=1)},
            {"expires_at": analysis.created_at}, {"expires_at": analysis.created_at + timedelta(days=91)},
            {"generated_at": analysis.created_at - timedelta(seconds=1)},
            {"generated_at": analysis.expires_at}, {"status": "reviewed"},
            {"reviewed_by": self.teacher, "reviewed_at": timezone.now()},
        ):
            with self.subTest(fields=tuple(values)), self.assertRaises(IntegrityError), transaction.atomic():
                LearningAnalysis.objects.filter(pk=analysis.pk).update(**values)

    def test_identidad_corte_caducidad_y_revision_no_se_sustituyen(self):
        analysis = self.analysis()
        for field, value in (("owner", self.admin), ("student", self.other), ("trigger_run", self.history),
                             ("cutoff_at", timezone.now()), ("expires_at", analysis.expires_at + timedelta(days=1)),
                             ("created_at", analysis.created_at + timedelta(days=1))):
            setattr(analysis, field, value)
            with self.subTest(field=field), self.assertRaises(ValidationError):
                analysis.save()
            analysis.refresh_from_db()
        analysis.revision = 2
        with self.assertRaises(ValidationError) as error:
            analysis.save()
        self.assertEqual(error.exception.code, "analysis_revision_conflict")

    def test_guardado_parcial_preserva_campos_y_snapshot_no_se_reemplaza(self):
        analysis = self.analysis()
        analysis.evidence_snapshot = {"fixture": "primera evidencia"}
        analysis.save(update_fields=["evidence_snapshot"])
        analysis.evidence_snapshot = {"fixture": "cambio no seleccionado"}
        analysis.error_code = "provider_unavailable"
        analysis.save(update_fields=["error_code"])
        self.assertEqual(analysis.evidence_snapshot, {"fixture": "primera evidencia"})
        analysis.evidence_snapshot = {"fixture": "sustitución"}
        with self.assertRaises(ValidationError):
            analysis.save()

    def test_revision_humana_autorizada_y_publicacion_revisada_inmutable(self):
        analysis = self.generated()
        for reviewer in (self.other, self.student):
            analysis.reviewed_by, analysis.reviewed_at, analysis.status = reviewer, timezone.now(), "reviewed"
            with self.subTest(reviewer=reviewer.pk), self.assertRaises(ValidationError):
                analysis.save()
            analysis.refresh_from_db()
        analysis.reviewed_by, analysis.reviewed_at, analysis.status = self.admin, timezone.now(), "reviewed"
        analysis.save()
        analysis.content = {"summary": "Cambio posterior"}
        with self.assertRaises(ValidationError):
            analysis.save()
        analysis.status = "invalidated"
        with self.assertRaises(ValidationError):
            analysis.save()
        analysis.refresh_from_db()
        analysis.status = "invalidated"
        analysis.save(update_fields=["status"])
        self.assertIsNone(analysis.reviewed_by_id)
        self.assertIsNone(analysis.reviewed_at)

    def test_caducidad_no_se_renueva_al_generar_revisar_o_cambiar_configuracion(self):
        analysis = self.generated()
        expiry = analysis.expires_at
        analysis.reviewed_by, analysis.reviewed_at, analysis.status = self.teacher, timezone.now(), "reviewed"
        with override_settings(LEARNING_RETENTION_DAYS=365):
            analysis.save()
        self.assertEqual(analysis.expires_at, expiry)
        with patch("learning.models.timezone.now", return_value=expiry):
            self.assertFalse(LearningAnalysis.objects.unexpired().exists())


class AnalysisEvidenceTests(AnalysisFixture):
    def test_evidencia_mas_antigua_limita_caducidad_del_informe_reciente(self):
        current = timezone.now()
        with patch("learning.models.timezone.now", return_value=current - timedelta(days=80)):
            old = self.completed_run()
        # La referencia se finaliza después de ambas evidencias.
        self.trigger = self.completed_run()
        analysis = self.analysis()
        LearningAnalysisEvidence.objects.create(analysis=analysis, run=old)
        analysis.refresh_from_db()
        self.assertEqual(analysis.expires_at, old.expires_at)
        self.assertLess(analysis.expires_at, self.trigger.expires_at)
        with patch("learning.models.timezone.now", return_value=old.expires_at):
            self.assertFalse(visible_analyses(self.teacher).exists())

    def test_no_incluye_otro_estudiante_futuro_o_evidencia_ajena(self):
        analysis = self.analysis()
        future = self.completed_run()
        with self.assertRaises(ValidationError):
            LearningAnalysisEvidence.objects.create(analysis=analysis, run=future)
        second = self.user("analisis-estudiante-dos", "estudiante")
        activity, _ = self.publication(student=second)
        other_student_run = self.completed_run(activity, second)
        with self.assertRaises(ValidationError):
            LearningAnalysisEvidence.objects.create(analysis=analysis, run=other_student_run)
        self.activity.owner = self.other
        self.activity.save(update_fields=["owner"])
        with self.assertRaises(ValidationError):
            self.attach_history(analysis)

    def test_limites_de_historial_y_actividades_se_rechazan_sin_recorte_silencioso(self):
        analysis = self.analysis()
        with override_settings(LEARNING_ANALYSIS_HISTORY_LIMIT=1):
            with self.assertRaises(ValidationError):
                self.attach_history(analysis)
        activity, _ = self.publication()
        prior = self.completed_run(activity)
        self.trigger = self.completed_run()
        analysis.delete()
        analysis = self.analysis()
        with override_settings(LEARNING_ANALYSIS_ACTIVITY_LIMIT=1):
            with self.assertRaises(ValidationError):
                LearningAnalysisEvidence.objects.create(analysis=analysis, run=prior)

    def test_relacion_unica_inmutable_y_managers_m2m_no_omiten_validacion(self):
        analysis = self.analysis()
        link = self.attach_history(analysis)
        with self.assertRaises(ValidationError):
            self.attach_history(analysis)
        duplicate = LearningAnalysisEvidence(analysis=analysis, run=self.history)
        with self.assertRaises(IntegrityError), transaction.atomic():
            LearningAnalysisEvidence.objects.bulk_create([duplicate])
        for operation in (lambda: link.save(), lambda: link.delete(), lambda: analysis.source_runs.add(self.history),
                          lambda: analysis.source_runs.remove(self.history), lambda: analysis.source_runs.clear(),
                          lambda: self.history.evidence_for_analyses.clear()):
            with self.assertRaises(ValidationError):
                operation()

    def test_snapshot_fijado_o_generacion_iniciada_impiden_agregar_evidencia(self):
        analysis = self.analysis()
        analysis.evidence_snapshot = {"fixture": "evidencia fijada"}
        analysis.save(update_fields=["evidence_snapshot"])
        with self.assertRaises(ValidationError):
            self.attach_history(analysis)
        analysis.delete()
        analysis = self.analysis()
        analysis.status = "processing"
        analysis.save(update_fields=["status"])
        with self.assertRaises(ValidationError):
            self.attach_history(analysis)

    def test_borrar_trigger_o_estudiante_elimina_informe_y_relaciones_en_cascada(self):
        analysis = self.analysis()
        self.attach_history(analysis)
        self.trigger.delete()
        self.assertFalse(LearningAnalysis.objects.exists())
        self.assertFalse(LearningAnalysisEvidence.objects.exists())
        self.trigger = self.completed_run()
        analysis = self.analysis()
        self.attach_history(analysis)
        self.student.delete()
        self.assertFalse(LearningAnalysis.objects.exists())
        self.assertFalse(LearningAnalysisEvidence.objects.exists())

    def test_evidencia_no_se_borra_silenciosamente_sin_el_informe_dependiente(self):
        analysis = self.analysis()
        self.attach_history(analysis)
        with self.assertRaises(RestrictedError):
            self.history.delete()
        analysis.delete()
        self.history.delete()


class AnalysisAccessTests(AnalysisFixture):
    def test_destinatario_y_admin_ven_informe_otros_usuarios_no(self):
        analysis = self.analysis()
        self.assertEqual(list(visible_analyses(self.teacher)), [analysis])
        self.assertEqual(list(visible_analyses(self.admin)), [analysis])
        for user in (self.other, self.student, AnonymousUser()):
            self.assertFalse(visible_analyses(user).exists())

    def test_revocacion_sobre_cualquier_evidencia_oculta_narrativa_completa(self):
        activity, _ = self.publication()
        history = self.completed_run(activity)
        self.trigger = self.completed_run()
        analysis = self.analysis()
        LearningAnalysisEvidence.objects.create(analysis=analysis, run=history)
        self.assertTrue(visible_analyses(self.teacher).exists())
        activity.students.remove(self.student)
        self.assertFalse(visible_analyses(self.teacher).exists())
        self.assertFalse(visible_analyses(self.admin).exists())
        self.assertTrue(LearningAnalysis.objects.filter(pk=analysis.pk).exists())

    def test_usuario_desactivado_no_verificado_o_sin_rol_no_consulta(self):
        self.analysis()
        EmailAddress.objects.filter(user=self.teacher).update(verified=False)
        self.assertFalse(visible_analyses(self.teacher).exists())
        EmailAddress.objects.filter(user=self.teacher).update(verified=True)
        User.objects.filter(pk=self.teacher.pk).update(is_active=False)
        self.assertFalse(visible_analyses(self.teacher).exists())
        User.objects.filter(pk=self.teacher.pk).update(is_active=True)
        self.teacher.groups.clear()
        self.assertFalse(visible_analyses(self.teacher).exists())

    def test_invalidacion_se_puede_guardar_tras_revocacion_sin_reactivar_informe(self):
        analysis = self.analysis()
        self.activity.students.remove(self.student)
        analysis.status = "invalidated"
        analysis.save(update_fields=["status"])
        self.assertFalse(visible_analyses(self.teacher).exists())
        analysis.status = "pending"
        with self.assertRaises(ValidationError):
            analysis.save(update_fields=["status"])

    def test_consulta_tambien_oculta_relaciones_incoherentes_insertadas_omitiendo_el_modelo(self):
        second = self.user("evidencia-estudiante-dos", "estudiante")
        activity, _ = self.publication(student=second)
        other_student_run = self.completed_run(activity, second)
        self.trigger = self.completed_run()
        analysis = self.analysis()
        # Simula una escritura interna incorrecta que omitió las guardas del modelo.
        LearningAnalysisEvidence.objects.bulk_create([
            LearningAnalysisEvidence(analysis=analysis, run=other_student_run),
        ])
        self.assertFalse(visible_analyses(self.teacher).exists())
        self.assertFalse(visible_analyses(self.admin).exists())
