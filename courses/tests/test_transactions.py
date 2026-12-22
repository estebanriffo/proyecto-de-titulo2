from concurrent.futures import ThreadPoolExecutor, TimeoutError
from threading import Barrier, Event
from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, transaction
from django.http import Http404
from django.test import override_settings

from activities.assignments import assignment_gate
from courses.models import CourseMembership
from courses.services import create_course, change_assignment, change_membership
from learning.services import submit_answer
from learning.tests.fixtures import RunTransactionFixture


@override_settings(GEMINI_ENABLED=False)
class CourseTransactionTests(RunTransactionFixture):
    def setUp(self):
        super().setUp()
        self.course = create_course(user=self.teacher, name="Curso concurrente")

    @staticmethod
    def threaded(action):
        close_old_connections()
        try:
            return action()
        finally:
            connection.close()

    def setup_access(self):
        self.course = change_membership(user=self.teacher, course_id=self.course.pk, revision=1, student_id=self.student.pk, active=True)
        self.course = change_assignment(user=self.teacher, course_id=self.course.pk, revision=self.course.revision, activity_id=self.activity.pk, active=True)
        self.activity.students.clear()
        self.run, _ = self.start()

    def answer(self):
        return submit_answer(request=self.request(), activity_id=self.activity.pk, run_id=self.run.pk,
            event_id=uuid4(), item_id="ejercicio_1", selection="animales", element_id="oveja")

    def withdraw(self):
        return change_membership(user=self.teacher, course_id=self.course.pk, revision=self.course.revision, student_id=self.student.pk, active=False)

    def test_two_membership_posts_same_revision_one_wins_without_duplicate(self):
        barrier = Barrier(2)
        def add():
            barrier.wait(timeout=10)
            try:
                change_membership(user=self.teacher, course_id=self.course.pk, revision=1, student_id=self.student.pk, active=True)
                return "saved"
            except ValidationError as error:
                return error.code
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(self.threaded, add) for _ in range(2)]
            results = [task.result(timeout=15) for task in tasks]
        self.assertCountEqual(results, ["saved", "revision_conflict"])
        self.assertEqual(CourseMembership.objects.count(), 1)

    def test_withdrawal_admitted_first_prevents_later_event(self):
        self.setup_access()
        reserved, release, attempting = Event(), Event(), Event()
        def withdrawal():
            with transaction.atomic():
                assignment_gate(write=True)
                self.withdraw()
                reserved.set()
                if not release.wait(10): raise RuntimeError("Sin liberación de prueba")
        def answer():
            attempting.set()
            return self.answer()
        with ThreadPoolExecutor(max_workers=2) as pool:
            writer = pool.submit(self.threaded, withdrawal)
            try:
                self.assertTrue(reserved.wait(10))
                reader = pool.submit(self.threaded, answer)
                self.assertTrue(attempting.wait(10))
                with self.assertRaises(TimeoutError): reader.result(timeout=.25)
            finally:
                release.set()
            writer.result(timeout=10)
            with self.assertRaises(Http404): reader.result(timeout=10)
        self.assertEqual(self.run.events.count(), 0)

    def test_admitted_answer_completes_before_withdrawal(self):
        self.setup_access()
        reserved, release, attempting = Event(), Event(), Event()
        from adaptations.services.evaluation import evaluate_answer
        def evaluate(*args, **kwargs):
            reserved.set()
            if not release.wait(10): raise RuntimeError("Sin liberación de prueba")
            return evaluate_answer(*args, **kwargs)
        def withdrawal():
            attempting.set()
            return self.withdraw()
        with patch("adaptations.services.evaluation.evaluate_answer", side_effect=evaluate), ThreadPoolExecutor(max_workers=2) as pool:
            reader = pool.submit(self.threaded, self.answer)
            try:
                self.assertTrue(reserved.wait(10))
                writer = pool.submit(self.threaded, withdrawal)
                self.assertTrue(attempting.wait(10))
                with self.assertRaises(TimeoutError): writer.result(timeout=.25)
            finally:
                release.set()
            self.assertTrue(reader.result(timeout=10)["is_correct"])
            writer.result(timeout=10)
        self.assertEqual(self.run.events.count(), 1)
