import json
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, override_settings
from django.urls import reverse

from activities.access import visible_activities
from activities.models import Activity
from learning.access import visible_runs, visible_analyses
from learning.analysis import prepare_analysis
from learning.models import StudentActivityRun, LearningAnalysis
from learning.services import finish_run, submit_answer
from learning.tests.fixtures import RunFixture
from courses.access import can_manage_courses
from courses.models import Course, CourseMembership, CourseActivityAssignment
from courses.services import create_course, edit_course, archive_course, change_membership, change_assignment


@override_settings(GEMINI_ENABLED=False, SECURE_SSL_REDIRECT=False)
class CourseTests(RunFixture):
    def setUp(self):
        super().setUp()
        self.course = create_course(user=self.teacher, name="Matemáticas 1A")
        self.client.force_login(self.teacher)

    def membership(self, active=True, student=None):
        self.course.refresh_from_db()
        self.course = change_membership(user=self.teacher, course_id=self.course.pk,
            revision=self.course.revision, student_id=(student or self.student).pk, active=active)

    def assignment(self, active=True):
        self.course.refresh_from_db()
        self.course = change_assignment(user=self.teacher, course_id=self.course.pk,
            revision=self.course.revision, activity_id=self.activity.pk, active=active)

    def student_post(self, name, data):
        self.client.force_login(self.student)
        args = [self.activity.pk, data["run_id"]] if name == "finish" else [self.activity.pk]
        payload = {} if name == "finish" else data
        return self.client.post(reverse("activities:" + name, args=args),
            json.dumps(payload), content_type="application/json")

    def test_create_owner_empty_edit_name_uniqueness_and_noop(self):
        response = self.client.post(reverse("courses:create"), {"name": "Lenguaje", "description": "Curso ficticio", "owner": self.other.pk})
        self.assertEqual(response.status_code, 302)
        course = Course.objects.get(name="Lenguaje"); self.assertEqual(course.owner, self.teacher)
        self.assertFalse(course.memberships.exists()); self.assertFalse(course.activity_assignments.exists())
        changed = edit_course(user=self.teacher, course_id=course.pk, revision=1, name="Lenguaje", description="Curso ficticio")
        self.assertEqual(changed.revision, 1)
        changed = edit_course(user=self.teacher, course_id=course.pk, revision=1, name="Lenguaje B")
        self.assertEqual(changed.pk, course.pk); self.assertEqual(changed.revision, 2)
        with self.assertRaises(ValidationError): create_course(user=self.teacher, name=" lenguaje b ")
        self.assertEqual(create_course(user=self.other, name="Lenguaje B").owner, self.other)

    def test_invalid_names_and_stale_edit_keep_previous_data(self):
        for name in (" ", "a"*101, "<script>"):
            response = self.client.post(reverse("courses:create"), {"name": name})
            self.assertEqual(response.status_code, 400)
        course = edit_course(user=self.teacher, course_id=self.course.pk, revision=1, name="Nuevo nombre")
        response = self.client.post(reverse("courses:edit", args=[course.pk]), {"name": "Mi texto pendiente", "revision": 1})
        self.assertEqual(response.status_code, 409); self.assertContains(response, "Mi texto pendiente", status_code=409)
        course.refresh_from_db(); self.assertEqual(course.name, "Nuevo nombre")

    def test_ownership_admin_supervision_and_forbidden_roles(self):
        for user, expected in ((self.teacher, 200), (self.other, 404), (self.admin, 200), (self.student, 403)):
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse("courses:detail", args=[self.course.pk])).status_code, expected)
        self.client.logout(); self.assertEqual(self.client.get(reverse("courses:list")).status_code, 302)
        self.client.force_login(self.teacher)
        self.teacher.groups.add(Group.objects.get(name="estudiante"))
        self.assertEqual(self.client.get(reverse("courses:list")).status_code, 403)

    def test_post_csrf_and_get_cannot_mutate(self):
        client = Client(enforce_csrf_checks=True); client.force_login(self.teacher)
        url = reverse("courses:add_student", args=[self.course.pk])
        self.assertEqual(client.post(url, {"revision": 1, "student_id": self.student.pk, "confirm": True}).status_code, 403)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertFalse(self.course.memberships.exists())
        response = self.client.post(url, {"revision": 1, "student_id": self.student.pk})
        self.assertEqual(response.status_code, 400); self.assertFalse(self.course.memberships.exists())

    def test_search_exact_case_insensitive_and_no_directory_or_automatic_add(self):
        url = reverse("courses:student_search", args=[self.course.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {"email": ""}).status_code, 400)
        response = self.client.post(url, {"email": self.student.email.upper()})
        self.assertContains(response, "Confirmar incorporación")
        self.assertNotContains(response, self.other.email)
        self.assertFalse(self.course.memberships.exists())
        for email in ("unknown@aprendo.example", self.teacher.email, self.admin.email):
            response = self.client.post(url, {"email": email})
            self.assertEqual(response.status_code, 400)
            self.assertContains(response, "No hay un alumno habilitado", status_code=400)

    def test_ineligible_membership_and_role_verification_rechecked(self):
        for kind in ("inactive", "unverified", "admin", "teacher"):
            if kind == "inactive": self.student.is_active = False; self.student.save()
            if kind == "unverified": EmailAddress.objects.filter(user=self.student).update(verified=False)
            if kind in {"admin", "teacher"}: self.student.groups.add(Group.objects.get(name={"admin": "administrador", "teacher": "docente"}[kind]))
            with self.assertRaises(ValidationError): self.membership()
            self.student.is_active = True; self.student.save()
            EmailAddress.objects.filter(user=self.student).update(verified=True)
            self.student.groups.set([Group.objects.get(name="estudiante")])

    def test_multiple_courses_replay_reactivate_and_sql_unique(self):
        self.membership(); self.membership()
        other = create_course(user=self.teacher, name="Lenguaje")
        change_membership(user=self.teacher, course_id=other.pk, revision=1, student_id=self.student.pk, active=True)
        self.assertEqual(self.student.course_memberships.filter(is_active=True).count(), 2)
        self.membership(False); self.membership(True)
        self.assertEqual(self.course.memberships.count(), 1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            CourseMembership.objects.create(course=self.course, student=self.student)

    def test_course_only_grants_access_and_labels_do_not_show_roster(self):
        self.activity.students.clear(); self.assignment()
        self.assertFalse(visible_activities(self.student).exists())
        self.membership()
        self.assertEqual(list(visible_activities(self.student)), [self.activity])
        self.client.force_login(self.student)
        page = self.client.get(reverse("activities:list"))
        self.assertContains(page, "Curso: Matemáticas 1A")
        self.assertNotContains(page, self.teacher.email)
        self.assertNotContains(page, self.other.email)
        self.assertContains(self.client.get(reverse("activities:play", args=[self.activity.pk])), "Finalizar actividad")

    def test_union_direct_or_other_course_survives_removal_without_duplicates(self):
        self.assignment(); self.membership()
        other = create_course(user=self.teacher, name="Segundo curso")
        other = change_membership(user=self.teacher, course_id=other.pk, revision=1, student_id=self.student.pk, active=True)
        change_assignment(user=self.teacher, course_id=other.pk, revision=other.revision, activity_id=self.activity.pk, active=True)
        self.assertEqual(visible_activities(self.student).count(), 1)
        self.membership(False)
        self.assertTrue(visible_activities(self.student).exists())
        self.activity.students.clear(); self.assertTrue(visible_activities(self.student).exists())
        other.refresh_from_db(); archive_course(user=self.teacher, course_id=other.pk, revision=other.revision)
        self.assertFalse(visible_activities(self.student).exists())

    def test_course_only_execution_resume_events_finish_and_analysis_evidence(self):
        self.activity.students.clear(); self.assignment(); self.membership()
        run, created = self.start(); self.assertTrue(created)
        again, created = self.start(); self.assertFalse(created); self.assertEqual(run.pk, again.pk)
        result = submit_answer(request=self.request(), activity_id=self.activity.pk, run_id=run.pk, event_id=uuid4(),
            item_id="ejercicio_1", selection="animales", element_id="oveja")
        self.assertTrue(result["is_correct"])
        self.assertEqual(visible_runs(self.teacher).count(), 1)
        run, _ = finish_run(request=self.request(), activity_id=self.activity.pk, run_id=run.pk)
        report = LearningAnalysis.objects.get(trigger_run=run)
        self.assertTrue(visible_analyses(self.teacher).filter(pk=report.pk).exists())
        prepare_analysis(report.pk)
        self.assertFalse(visible_analyses(self.other).exists())
        self.membership(False)
        self.assertFalse(visible_runs(self.teacher).exists()); self.assertFalse(visible_analyses(self.teacher).exists())
        self.assertEqual(run.events.count(), 1)

    def test_revocation_blocks_all_runtime_endpoints_but_preserves_data(self):
        self.activity.students.clear(); self.assignment(); self.membership()
        run, _ = self.start(); self.membership(False)
        for route, data in (("attempt", {"run_id": str(run.pk), "event_id": str(uuid4()), "item_id": "ejercicio_1", "selection": "animales", "element_id": "oveja"}),
                ("hint", {"run_id": str(run.pk), "event_id": str(uuid4()), "unit_key": "u1", "hint_index": 0}),
                ("finish", {"run_id": str(run.pk)})):
            self.assertEqual(self.student_post(route, data).status_code, 404)
        self.assertEqual(self.client.get(reverse("activities:content", args=[self.activity.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("activities:cover", args=[self.activity.pk])).status_code, 404)
        self.assertEqual(StudentActivityRun.objects.count(), 1); self.assertEqual(run.events.count(), 0)

    def test_archive_does_not_delete_assignments_or_runs_and_direct_survives(self):
        self.assignment(); self.membership(); run, _ = self.start()
        archived = archive_course(user=self.admin, course_id=self.course.pk, revision=self.course.revision)
        self.assertFalse(archived.is_active); self.assertTrue(visible_activities(self.student).exists())
        self.assertTrue(CourseActivityAssignment.objects.exists()); self.assertTrue(CourseMembership.objects.exists())
        self.assertTrue(StudentActivityRun.objects.filter(pk=run.pk).exists())
        self.activity.students.clear(); self.assertFalse(visible_activities(self.student).exists())

    def test_cross_owner_or_unpublished_assignment_and_archived_changes_rejected(self):
        foreign = Activity.objects.create(owner=self.other, title="Ajena", is_active=True)
        self.assertEqual(self.client.post(reverse("courses:assign_activity", args=[self.course.pk]),
            {"revision": 1, "activity_id": foreign.pk, "confirm": True}).status_code, 404)
        self.activity.is_active = False; self.activity.save()
        with self.assertRaises(ValidationError): self.assignment()
        archive_course(user=self.teacher, course_id=self.course.pk, revision=1)
        with self.assertRaises(ValidationError): self.membership()

    def test_owner_revocation_removes_course_permission(self):
        self.activity.students.clear(); self.assignment(); self.membership()
        self.teacher.groups.clear()
        self.assertFalse(visible_activities(self.student).exists())

    def test_student_deletion_cascades_memberships_and_archive_allows_reused_name(self):
        self.membership()
        self.student.delete()
        self.assertFalse(CourseMembership.objects.exists())
        archive_course(user=self.teacher, course_id=self.course.pk, revision=self.course.revision)
        course = create_course(user=self.teacher, name=self.course.name)
        self.assertNotEqual(course.pk, self.course.pk)

    def test_pagination_and_safe_head_no_mutations(self):
        Course.objects.bulk_create([Course(owner=self.teacher, name=f"Curso {i}") for i in range(26)])
        response = self.client.get(reverse("courses:list")); self.assertEqual(len(response.context["page"]), 25)
        head = self.client.head(reverse("courses:detail", args=[self.course.pk]))
        self.assertEqual(head.status_code, 200); self.assertEqual(head.content, b"")
        self.assertIn("no-store", head.headers["Cache-Control"])
