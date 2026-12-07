from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.contrib.auth.models import AnonymousUser, Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.http import Http404
from django.test import override_settings
from django.utils import timezone

from accounts.models import User
from activities.models import Activity
from adaptations.models import ActivityAdaptation
from learning.models import StudentActivityRun, StudentRunStartRequest
from learning.snapshots import content_snapshot

from .fixtures import RunFixture


class StudentRunModelTests(RunFixture):
    def test_guarda_revision_hash_unidades_y_fechas_calculadas_por_servidor(self):
        run = StudentActivityRun.objects.create(student=self.student, activity=self.activity)
        run.refresh_from_db()
        self.assertEqual(run.status, "in_progress")
        self.assertEqual(run.last_event_sequence, 0)
        self.assertIsNone(run.completed_at)
        for key, value in content_snapshot(self.adaptation).items():
            self.assertEqual(getattr(run, key), value)
        self.assertEqual(run.expires_at - run.created_at, timedelta(days=90))
        self.assertEqual(StudentRunStartRequest.objects.get(pk=run.start_request_key).run_id, run.pk)

    def test_solo_se_admiten_estudiantes_activos_verificados_y_asignados(self):
        for user in (self.teacher, self.admin, self.other):
            with self.subTest(user=user.pk), self.assertRaises(ValidationError):
                StudentActivityRun.objects.create(student=user, activity=self.activity)
        self.activity.students.remove(self.student)
        with self.assertRaises(ValidationError):
            StudentActivityRun.objects.create(student=self.student, activity=self.activity)

    def test_rechaza_fuente_no_publicada_y_actividad_tradicional(self):
        traditional = Activity.objects.create(owner=self.teacher, title="Sin contrato", is_active=True)
        traditional.students.add(self.student)
        with self.assertRaises(ValidationError):
            StudentActivityRun.objects.create(student=self.student, activity=traditional)
        self.activity.is_active = False
        self.activity.save()
        with self.assertRaises(ValidationError):
            StudentActivityRun.objects.create(student=self.student, activity=self.activity)
        self.activity.is_active = True
        self.activity.save()
        ActivityAdaptation.objects.filter(pk=self.adaptation.pk).update(status="draft")
        with self.assertRaises(ValidationError):
            StudentActivityRun.objects.create(student=self.student, activity=self.activity)

    def test_metadatos_forjados_no_sustituyen_la_revision_publicada(self):
        for values in ({"content_revision": 999}, {"content_sha256": "0" * 64},
                       {"unit_manifest": [{"unit_key": "ajena"}]}, {"last_event_sequence": 9},
                       {"status": "completed"}):
            with self.subTest(fields=tuple(values)), self.assertRaises(ValidationError):
                StudentActivityRun.objects.create(student=self.student, activity=self.activity, **values)
        self.assertFalse(StudentActivityRun.objects.exists())

    def test_unica_ejecucion_abierta_en_postgresql_incluso_sin_validar_modelo(self):
        run, _ = self.start()
        duplicate = deepcopy(run)
        duplicate.pk, duplicate.start_request_key = uuid4(), uuid4()
        with self.assertRaises(IntegrityError), transaction.atomic():
            StudentActivityRun.objects.bulk_create([duplicate])
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        next_run, created = self.start()
        self.assertTrue(created)
        self.assertNotEqual(next_run.pk, run.pk)

    def test_restricciones_de_estado_fechas_hash_y_revision_en_postgresql(self):
        run, _ = self.start()
        for values in (
            {"status": "otro"}, {"content_revision": 0}, {"content_sha256": "invalido"},
            {"status": "completed"}, {"completed_at": timezone.now()},
            {"status": "completed", "completed_at": run.created_at - timedelta(seconds=1)},
            {"status": "completed", "completed_at": run.expires_at + timedelta(seconds=1)},
            {"expires_at": run.created_at}, {"expires_at": run.created_at + timedelta(days=91)},
        ):
            with self.subTest(fields=tuple(values)), self.assertRaises(IntegrityError), transaction.atomic():
                StudentActivityRun.objects.filter(pk=run.pk).update(**values)

    def test_revision_identidad_manifiesto_y_caducidad_son_inmutables(self):
        run, _ = self.start()
        for field, value in (("student", self.other), ("activity", Activity(id=uuid4())),
                             ("start_request_key", uuid4()), ("content_revision", 999),
                             ("content_sha256", "0" * 64), ("unit_manifest", []),
                             ("created_at", run.created_at + timedelta(days=1)),
                             ("expires_at", run.expires_at + timedelta(days=1))):
            setattr(run, field, value)
            with self.subTest(field=field), self.assertRaises(ValidationError):
                run.save()
            run.refresh_from_db()
        with self.assertRaises(ValueError):
            run.save(update_fields=["expires_at"])

    def test_no_mezcla_contenido_o_revision_distintos(self):
        run, _ = self.start()
        content = deepcopy(self.adaptation.content)
        content["items"][0]["prompt"] = "Otro texto educativo."
        ActivityAdaptation.objects.filter(pk=self.adaptation.pk).update(content=content)
        run.last_event_sequence = 1
        with self.assertRaises(ValidationError) as error:
            run.save(update_fields=["last_event_sequence"])
        self.assertEqual(error.exception.code, "run_content_changed")

    def test_cierre_terminal_y_secuencia_no_decreciente(self):
        run, _ = self.start()
        run.last_event_sequence = 1
        run.save(update_fields=["last_event_sequence"])
        run.last_event_sequence = 0
        with self.assertRaises(ValidationError):
            run.save(update_fields=["last_event_sequence"])
        run.refresh_from_db()
        run.status = "abandoned"
        run.save(update_fields=["status"])
        run.status = "in_progress"
        with self.assertRaises(ValidationError) as error:
            run.save()
        self.assertEqual(error.exception.code, "run_closed")

    def test_guardado_parcial_no_reemplaza_datos_no_seleccionados(self):
        run, _ = self.start()
        run.unit_manifest = [{"unit_key": "cambio no seleccionado"}]
        run.last_event_sequence = 1
        run.save(update_fields=["last_event_sequence"])
        self.assertEqual(run.unit_manifest, content_snapshot(self.adaptation)["unit_manifest"])

    def test_caducidad_no_se_renueva_al_guardar_y_se_excluye_al_vencer(self):
        run, _ = self.start()
        expires = run.expires_at
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        self.assertEqual(run.expires_at, expires)
        with patch("learning.models.timezone.now", return_value=expires):
            self.assertFalse(StudentActivityRun.objects.unexpired().exists())

    def test_retencion_configurable_no_supera_noventa_dias_y_no_admite_fechas_del_cliente(self):
        for days, expected in ((7, 7), (365, 90)):
            with self.subTest(days=days), override_settings(LEARNING_RETENTION_DAYS=days):
                self.activity, _ = self.publication()
                future = timezone.now() + timedelta(days=365)
                run = StudentActivityRun.objects.create(
                    student=self.student, activity=self.activity, created_at=future, expires_at=future,
                )
                self.assertLess(run.created_at, future)
                self.assertEqual(run.expires_at - run.created_at, timedelta(days=expected))

    def test_borrar_estudiante_elimina_ejecuciones_y_claves_actividad_esta_protegida(self):
        run, _ = self.start()
        with self.assertRaises(ProtectedError):
            self.activity.delete()
        self.student.delete()
        self.assertFalse(StudentActivityRun.objects.filter(pk=run.pk).exists())
        self.assertFalse(StudentRunStartRequest.objects.exists())

    def test_claves_de_inicio_inmutables_y_unicas(self):
        run, _ = self.start()
        reservation = StudentRunStartRequest.objects.get(pk=run.start_request_key)
        with self.assertRaises(ValidationError):
            reservation.save()
        with self.assertRaises(ValidationError):
            StudentRunStartRequest.objects.create(id=run.start_request_key, run=run)


class StudentRunStartTests(RunFixture):
    def test_estudiante_se_toma_de_la_sesion_y_no_del_cuerpo(self):
        request = self.request(student_id=self.other.pk, student=self.other.pk, content_revision=999, is_correct=True)
        run, created = self.start(request=request)
        self.assertTrue(created)
        self.assertEqual(run.student_id, self.student.pk)
        self.assertEqual(run.content_revision, self.adaptation.revision)
        self.assertEqual(run.last_event_sequence, 0)

    def test_roles_visitantes_y_correos_no_verificados_no_generan_resultados(self):
        for user in (AnonymousUser(), self.teacher, self.other, self.admin):
            with self.subTest(user=type(user).__name__), self.assertRaises(PermissionDenied):
                self.start(request=self.request(user))
        EmailAddress.objects.filter(user=self.student).update(verified=False)
        with self.assertRaises(PermissionDenied):
            self.start()
        self.assertFalse(StudentActivityRun.objects.exists())

    def test_administrador_con_grupo_estudiantil_tambien_es_previsualizacion(self):
        self.admin.groups.add(Group.objects.get(name="estudiante"))
        self.activity.students.add(self.admin)
        with self.assertRaises(PermissionDenied):
            self.start(request=self.request(self.admin))

    def test_reenvio_antes_y_despues_de_finalizar_devuelve_misma_ejecucion(self):
        key = uuid4()
        run, created = self.start(request_key=key)
        same, second_created = self.start(request_key=key)
        self.assertTrue(created)
        self.assertFalse(second_created)
        self.assertEqual(run.pk, same.pk)
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        same, created = self.start(request_key=key)
        self.assertFalse(created)
        self.assertEqual(same.pk, run.pk)
        self.assertEqual(same.status, "completed")

    def test_reanudacion_con_nueva_clave_se_recuerda_incluso_despues_del_cierre(self):
        run, _ = self.start()
        resume_key = uuid4()
        resumed, created = self.start(request_key=resume_key)
        self.assertFalse(created)
        self.assertEqual(resumed.pk, run.pk)
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        late, created = self.start(request_key=resume_key)
        self.assertFalse(created)
        self.assertEqual(late.pk, run.pk)
        self.assertEqual(StudentActivityRun.objects.count(), 1)
        self.assertEqual(StudentRunStartRequest.objects.count(), 2)

    def test_nueva_practica_con_nueva_clave_conserva_historial(self):
        run, _ = self.start()
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])
        another, created = self.start()
        self.assertTrue(created)
        self.assertNotEqual(run.pk, another.pk)
        self.assertEqual(StudentActivityRun.objects.count(), 2)

    def test_clave_no_puede_reutilizarse_para_otro_estudiante_o_actividad(self):
        run, _ = self.start()
        second = self.user("segundo-estudiante", "estudiante")
        self.activity.students.add(second)
        with self.assertRaises(ValidationError) as error:
            self.start(request=self.request(second), request_key=run.start_request_key)
        self.assertEqual(error.exception.code, "start_request_conflict")
        other_activity, _ = self.publication()
        with self.assertRaises(ValidationError):
            self.start(activity_id=other_activity.pk, request_key=run.start_request_key)
        self.assertEqual(StudentActivityRun.objects.count(), 1)

    def test_revalida_permiso_y_cuenta_en_cada_reanudacion(self):
        run, _ = self.start()
        request = self.request()
        self.activity.students.remove(self.student)
        with self.assertRaises(Http404):
            self.start(request=request, request_key=run.start_request_key)
        self.activity.students.add(self.student)
        User.objects.filter(pk=self.student.pk).update(is_active=False)
        with self.assertRaises(PermissionDenied):
            self.start(request=request, request_key=run.start_request_key)

    def test_rechaza_recursos_inexistentes_inactivos_y_ajenos_con_404(self):
        with self.assertRaises(Http404):
            self.start(activity_id=uuid4())
        second = self.user("sin-asignacion", "estudiante")
        with self.assertRaises(Http404):
            self.start(request=self.request(second))
        self.activity.is_active = False
        self.activity.save()
        with self.assertRaises(Http404):
            self.start()

    def test_inicio_no_acepta_claves_invalidas(self):
        for key in (None, "invalida", 17, {}, ""):
            with self.subTest(key=key), self.assertRaises(ValidationError) as error:
                self.start(request_key=key)
            self.assertEqual(error.exception.code, "invalid_start_request_key")
        self.assertFalse(StudentActivityRun.objects.exists())

    def test_expiracion_exacta_no_renueva_resultados_y_permite_otra_practica(self):
        run, _ = self.start()
        old_expiry = run.expires_at
        with patch("learning.models.timezone.now", return_value=old_expiry):
            with self.assertRaises(ValidationError) as error:
                self.start(request_key=run.start_request_key)
            self.assertEqual(error.exception.code, "run_expired")
            another, created = self.start()
            self.assertTrue(created)
            self.assertNotEqual(another.pk, run.pk)
            run.refresh_from_db()
            self.assertEqual(run.status, "abandoned")
            self.assertEqual(run.expires_at, old_expiry)
            self.assertFalse(StudentActivityRun.objects.unexpired().filter(pk=run.pk).exists())

    def test_revision_alterada_no_se_mezcla_con_ejecucion_anterior(self):
        run, _ = self.start()
        ActivityAdaptation.objects.filter(pk=self.adaptation.pk).update(revision=2, reviewed_revision=2)
        with self.assertRaises(ValidationError) as error:
            self.start(request_key=run.start_request_key)
        self.assertEqual(error.exception.code, "run_content_changed")
