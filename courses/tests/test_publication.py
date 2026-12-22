from copy import deepcopy
from django.core.exceptions import ValidationError
from django.test import override_settings
from django.urls import reverse

from activities.models import Activity
from activities.access import visible_activities
from activities.tests import cover_image, web_package
from adaptations.models import REVIEW_KEYS
from adaptations.services.publishing import prepare_publication, publish_adaptation
from adaptations.tests.test_adaptations import AdaptationFixture
from adaptations.tests.test_adaptable_packages import PackageFixture
from courses.models import CourseActivityAssignment
from courses.services import create_course, change_membership


@override_settings(GEMINI_ENABLED=False, SECURE_SSL_REDIRECT=False)
class CoursePublicationTests(PackageFixture, AdaptationFixture):
    def setUp(self):
        super().setUp()
        self.prepare_registry()
        self.storage = override_settings(GODOT_ACTIVITIES_ROOT=self.root / "published")
        self.storage.enable(); self.addCleanup(self.storage.disable)
        self.course = create_course(user=self.teacher, name="Curso de prueba")
        self.proposal = self.draft(template_version="1.0.0")
        self.client.force_login(self.teacher)

    def prepare(self, **changes):
        args = dict(user=self.teacher, adaptation_id=self.proposal.pk, revision=self.proposal.revision,
            student_ids=[], course_ids=[self.course.pk], cover=cover_image())
        args.update(changes)
        self.proposal = prepare_publication(**args)

    def publish(self):
        return publish_adaptation(user=self.teacher, adaptation_id=self.proposal.pk, revision=self.proposal.revision,
            checks=dict.fromkeys(REVIEW_KEYS, True))

    def test_course_only_empty_then_join_access_without_mutating_content(self):
        content = deepcopy(self.proposal.content)
        self.prepare()
        activity = self.publish()
        self.assertFalse(activity.students.exists()); self.assertTrue(CourseActivityAssignment.objects.filter(activity=activity).exists())
        self.assertFalse(visible_activities(self.student).exists())
        self.course.refresh_from_db()
        change_membership(user=self.teacher, course_id=self.course.pk, revision=self.course.revision, student_id=self.student.pk, active=True)
        self.assertTrue(visible_activities(self.student).filter(pk=activity.pk).exists())
        self.proposal.refresh_from_db(); self.assertEqual(self.proposal.content, content)
        self.assertEqual(self.publish().pk, activity.pk)

    def test_roster_change_blocks_publication_until_reprepared(self):
        self.prepare()
        change_membership(user=self.teacher, course_id=self.course.pk, revision=self.course.revision, student_id=self.student.pk, active=True)
        with self.assertRaises(ValidationError) as result: self.publish()
        self.assertEqual(result.exception.code, "course_revision_conflict")
        self.assertFalse(Activity.objects.get(pk=self.proposal.activity_id).is_active)
        self.prepare(cover=None)
        self.assertTrue(self.publish().is_active)

    def test_mixed_and_individual_compatibility_reject_empty_or_foreign(self):
        self.prepare(student_ids=[self.student.pk], course_ids=[])
        self.assertNotIn("course_ids", self.proposal.publication_settings)
        before = self.proposal.revision
        self.prepare(student_ids=[self.student.pk]); self.assertGreater(self.proposal.revision, before)
        foreign = create_course(user=self.other, name="Ajeno")
        with self.assertRaises(ValidationError): self.prepare(course_ids=[foreign.pk])
        with self.assertRaises(ValidationError): self.prepare(course_ids=[], student_ids=[])

    def test_publication_http_course_selection_and_stale_roster_error(self):
        url = reverse("adaptations:publish", args=[self.proposal.pk])
        response = self.client.post(url, {"action": "prepare", "revision": self.proposal.revision,
            "courses": [self.course.pk], "image": cover_image()})
        self.assertEqual(response.status_code, 302)
        self.proposal.refresh_from_db()
        self.assertContains(self.client.get(url), self.course.name)
        change_membership(user=self.teacher, course_id=self.course.pk, revision=1, student_id=self.student.pk, active=True)
        response = self.client.post(url, {"action": "publish", "revision": self.proposal.revision, **dict.fromkeys(REVIEW_KEYS, True)})
        self.assertEqual(response.status_code, 409)
        self.assertContains(response, "Cambió un curso", status_code=409)

    def test_godot_upload_course_only_and_reject_foreign_course(self):
        response = self.client.post(reverse("activities:upload"), {"title": "Godot ficticio", "description": "Prueba de destinos",
            "courses": [self.course.pk], "package": web_package(), "image": cover_image()})
        self.assertEqual(response.status_code, 302)
        activity = Activity.objects.get(title="Godot ficticio")
        self.assertFalse(activity.is_active); self.assertFalse(activity.students.exists())
        self.assertTrue(activity.course_assignments.exists())
        foreign = create_course(user=self.other, name="Ajeno")
        response = self.client.post(reverse("activities:upload"), {"title": "Rechazado", "description": "Prueba de destinos",
            "courses": [foreign.pk], "package": web_package(), "image": cover_image()})
        self.assertEqual(response.status_code, 200); self.assertFalse(Activity.objects.filter(title="Rechazado").exists())

    def test_godot_review_detects_changed_roster_and_old_asset_token_is_revoked(self):
        from django.core import signing
        from activities.views import TOKEN_SALT
        self.client.post(reverse("activities:upload"), {"title": "Godot revisado", "description": "Prueba de destinatarios",
            "courses": [self.course.pk], "package": web_package(), "image": cover_image()})
        activity = Activity.objects.get(title="Godot revisado")
        url = reverse("activities:play", args=[activity.pk])
        page = self.client.get(url)
        token = page.context["review_form"].initial["audience_token"]
        self.course.refresh_from_db()
        self.course = change_membership(user=self.teacher, course_id=self.course.pk, revision=self.course.revision, student_id=self.student.pk, active=True)
        checks = {"clarity": True, "suitability": True, "distractions": True}
        self.assertContains(self.client.post(url, {**checks, "audience_token": token}), "Cambió un curso")
        activity.refresh_from_db(); self.assertFalse(activity.is_active)
        page = self.client.get(url)
        response = self.client.post(url, {**checks, "audience_token": page.context["review_form"].initial["audience_token"]})
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.student)
        signed = signing.dumps({"activity": str(activity.pk), "user": self.student.pk}, salt=TOKEN_SALT)
        asset_url = reverse("activities:asset", kwargs={"token": signed, "filename": activity.entrypoint})
        response = self.client.get(asset_url); self.assertEqual(response.status_code, 200)
        if response.streaming:
            b"".join(response.streaming_content)
        change_membership(user=self.teacher, course_id=self.course.pk, revision=self.course.revision, student_id=self.student.pk, active=False)
        self.assertEqual(self.client.get(asset_url).status_code, 404)

    def test_empty_course_label_and_no_migration_of_old_individual_targets(self):
        page = self.client.get(reverse("adaptations:publish", args=[self.proposal.pk]))
        self.assertContains(page, "curso vacío, todavía no habilita alumnos")
        self.prepare(student_ids=[self.student.pk], course_ids=[])
        activity = self.publish()
        self.assertEqual(list(activity.students.all()), [self.student])
        self.assertFalse(activity.course_assignments.exists())
