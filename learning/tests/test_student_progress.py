from datetime import timedelta
from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from courses.services import create_course, change_assignment, change_membership
from learning.models import StudentActivityRun, StudentInteractionEvent, LearningAnalysis
from learning.services import record_interaction_event
from .fixtures import RunFixture


@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False)
class StudentProgressTests(RunFixture):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.student)
        self.url = reverse("accounts:progress")

    def complete(self, run):
        run.status, run.completed_at = "completed", timezone.now()
        run.save(update_fields=["status", "completed_at"])

    def test_empty_summary_and_navigation_are_functional_without_writes(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Todavía no tienes prácticas registradas.")
        self.assertContains(response, "Ir a mis actividades")
        self.assertContains(response, "Prácticas finalizadas")
        self.assertNotContains(response, "Solo tutorial")
        self.assertNotContains(response, "solo contiene su tutorial")
        self.assertFalse(StudentActivityRun.objects.exists())
        self.assertFalse(StudentInteractionEvent.objects.exists())
        self.assertFalse(LearningAnalysis.objects.exists())
        self.assertEqual(response.context["totals"], {"completed": 0, "in_progress": 0})

    def test_real_metrics_completed_is_not_equivalent_to_all_resolved(self):
        run, _ = self.start()
        unit = run.unit_manifest[0]["unit_key"]
        from uuid import uuid4
        record_interaction_event(request=self.request(), run_id=run.pk, event_id=uuid4(),
            unit_key=unit, kind="answer", evaluated_correctness=True)
        self.complete(run)
        response = self.client.get(self.url)
        self.assertContains(response, "Resolviste 1 de 2 partes.")
        self.assertContains(response, "algunas partes pendientes")
        self.assertEqual(response.context["totals"], {"completed": 1, "in_progress": 0})
        self.assertEqual(response.context["rows"][0]["metrics"]["units_resolved"], 1)
        self.assertNotContains(response, "solution_categories")
        self.assertNotContains(response, "Abrir informe")

    def test_in_progress_has_resume_link_and_no_false_completion(self):
        run, _ = self.start()
        response = self.client.get(self.url)
        self.assertContains(response, "Continuar actividad")
        self.assertContains(response, "Resolviste 0 de 2 partes.")
        self.assertEqual(response.context["totals"], {"completed": 0, "in_progress": 1})
        self.assertContains(response, reverse("activities:play", args=[self.activity.pk]))

    def test_other_student_and_query_parameters_cannot_choose_identity(self):
        own, _ = self.start()
        another_student = self.user("otro-estudiante-progreso", "estudiante")
        foreign_activity, _ = self.publication(student=another_student)
        foreign_activity.title = "Actividad privada de otra cuenta"
        foreign_activity.save(update_fields=["title"])
        foreign, _ = self.start(request=self.request(another_student), activity_id=foreign_activity.pk)
        response = self.client.get(self.url, {"student_id": another_student.pk, "run_id": foreign.pk})
        self.assertEqual([row["run"].pk for row in response.context["rows"]], [own.pk])
        self.assertNotContains(response, "Actividad privada de otra cuenta")
        self.assertNotContains(response, another_student.email)
        self.assertNotContains(response, self.teacher.email)

    def test_expired_and_unassigned_results_hidden_without_deletion(self):
        run, _ = self.start()
        now = timezone.now()
        StudentActivityRun.objects.filter(pk=run.pk).update(created_at=now-timedelta(days=91), expires_at=now-timedelta(days=1))
        self.assertContains(self.client.get(self.url), "Todavía no tienes prácticas registradas.")
        self.assertTrue(StudentActivityRun.objects.filter(pk=run.pk).exists())
        current, _ = self.start()
        self.activity.students.clear()
        self.assertContains(self.client.get(self.url), "Todavía no tienes prácticas registradas.")
        self.assertTrue(StudentActivityRun.objects.filter(pk=current.pk).exists())

    def test_course_only_history_visible_then_revoked(self):
        course = create_course(user=self.teacher, name="Curso para progreso")
        course = change_membership(user=self.teacher, course_id=course.pk, revision=1, student_id=self.student.pk, active=True)
        course = change_assignment(user=self.teacher, course_id=course.pk, revision=course.revision, activity_id=self.activity.pk, active=True)
        self.activity.students.clear()
        self.start()
        self.assertEqual(self.client.get(self.url).context["totals"]["in_progress"], 1)
        change_membership(user=self.teacher, course_id=course.pk, revision=course.revision, student_id=self.student.pk, active=False)
        self.assertEqual(self.client.get(self.url).context["totals"]["in_progress"], 0)

    def test_teachers_admin_and_conflicting_roles_are_forbidden(self):
        for user in (self.teacher, self.other, self.admin):
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.url).status_code, 403)
        self.student.groups.add(Group.objects.get(name="docente"))
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_verification_revocation_and_anonymous(self):
        EmailAddress.objects.filter(user=self.student).update(verified=False)
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, "account/verified_email_required.html")
        self.assertNotContains(response, "Tus prácticas recientes")
        self.client.logout(); self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_pagination_totals_cover_all_pages_and_repeats_are_not_collapsed(self):
        for _ in range(11):
            run, _ = self.start(); self.complete(run)
        response = self.client.get(self.url)
        self.assertEqual(len(response.context["rows"]), 10)
        self.assertEqual(response.context["totals"]["completed"], 11)
        self.assertContains(response, "Siguiente")
        response = self.client.get(self.url, {"page": 2})
        self.assertEqual(len(response.context["rows"]), 1)
        self.assertEqual(response.context["totals"]["completed"], 11)

    def test_get_head_post_policy_and_no_external_calls(self):
        with patch("adaptations.services.gemini.GeminiProvider") as provider:
            page = self.client.get(self.url)
            self.assertIn("no-store", page.headers["Cache-Control"])
            response = self.client.head(self.url)
            self.assertEqual(response.status_code, 200); self.assertEqual(response.content, b"")
            self.assertEqual(self.client.post(self.url, {}).status_code, 405)
            provider.assert_not_called()
