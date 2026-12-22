"""Presupuesto de consultas y garantías del camino de registro optimizado."""
import json
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import connection
from django.db.models.signals import post_save
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from learning.access import can_record_results, recording_students
from learning.models import StudentInteractionEvent

from .fixtures import RunFixture


class RuntimePerformanceTests(RunFixture):
    def test_elegibilidad_sql_equivale_a_las_reglas_y_detecta_cambios(self):
        def check(user):
            self.assertEqual(recording_students().filter(pk=user.pk).exists(), can_record_results(user))
        for user in (self.student, self.teacher, self.admin, self.other):
            check(user)
        for role in ("docente", "administrador"):
            group = Group.objects.get_or_create(name=role)[0]
            self.student.groups.add(group)
            check(self.student)
            self.assertFalse(recording_students().filter(pk=self.student.pk).exists())
            self.student.groups.remove(group)
        for field, value in (("is_superuser", True), ("is_active", False)):
            original = getattr(self.student, field)
            setattr(self.student, field, value)
            self.student.save(update_fields=[field])
            check(self.student)
            setattr(self.student, field, original)
            self.student.save(update_fields=[field])
        for field in ("primary", "verified"):
            EmailAddress.objects.filter(user=self.student).update(**{field: False})
            check(self.student)
            self.assertFalse(recording_students().filter(pk=self.student.pk).exists())
            EmailAddress.objects.filter(user=self.student).update(**{field: True})
        self.student.email = self.student.email.upper()
        self.student.save(update_fields=["email"])
        check(self.student)
        self.assertTrue(recording_students().filter(pk=self.student.pk).exists())
        self.student.email = "correo-distinto@aprendo.example"
        self.student.save(update_fields=["email"])
        check(self.student)
        self.assertFalse(recording_students().filter(pk=self.student.pk).exists())

    def test_cursor_parcial_rechaza_tipos_y_valores_fuera_de_rango_sin_persistir(self):
        run, _ = self.start()
        for value in (-1, True, "1", 2 ** 40):
            with self.subTest(value=value):
                run.last_event_sequence = value
                with self.assertRaises(ValidationError):
                    run.save(update_fields=["last_event_sequence"])
                run.refresh_from_db()
                self.assertEqual(run.last_event_sequence, 0)

    def test_revocacion_tras_insertar_evento_revierte_evento_y_cursor(self):
        run, _ = self.start()
        def revoke(sender, instance, **kwargs):
            EmailAddress.objects.filter(user=self.student).update(verified=False)
        post_save.connect(revoke, sender=StudentInteractionEvent, weak=False)
        try:
            with self.assertRaises(ValidationError):
                StudentInteractionEvent.objects.create(run=run, unit_key=run.unit_manifest[0]["unit_key"],
                    kind="answer", is_correct=True)
        finally:
            post_save.disconnect(revoke, sender=StudentInteractionEvent)
        run.refresh_from_db()
        self.assertEqual(run.last_event_sequence, 0)
        self.assertFalse(run.events.exists())
        self.assertTrue(EmailAddress.objects.get(user=self.student, primary=True).verified)

    def test_registro_mantiene_presupuesto_de_consultas_al_crecer_el_historial(self):
        run, _ = self.start()
        self.client.force_login(self.student)
        def answer():
            return self.client.post(reverse("activities:attempt", args=[self.activity.pk]),
                json.dumps({"run_id": str(run.pk), "event_id": str(uuid4()),
                    "item_id": "ejercicio_1", "element_id": "oveja", "selection": "animales"}),
                content_type="application/json")
        with CaptureQueriesContext(connection) as initial:
            response = answer()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["is_correct"])
        for _ in range(10):
            self.assertEqual(answer().status_code, 200)
        with CaptureQueriesContext(connection) as later:
            response = answer()
        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(len(initial), 60)
        self.assertLessEqual(len(later), len(initial))
        self.assertEqual(run.events.count(), 12)
