from uuid import uuid4

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.test import RequestFactory
from django.utils import timezone

from accounts.models import User
from activities.models import Activity
from adaptations.models import ActivityAdaptation, REVIEW_KEYS
from adaptations.tests.content_fixtures import activity_content
from adaptations.tests.test_source_transactions import SourceTransactionFixture
from adaptations.tests.test_sources import SourceFixture
from learning.services import start_or_resume_run


class PublicationFixture:
    def publication(self, kind="clasificar", *, student=None, supports=None, hints=None):
        activity = Activity.objects.create(owner=self.teacher, title="Prueba ficticia", entrypoint="index.html")
        content = activity_content(kind)
        if supports is not None:
            content["supports"] = supports
        if hints is not None:
            for item in content["items"]:
                item["hints"] = hints
        adaptation = ActivityAdaptation.objects.create(
            owner=self.teacher, source=self.original, activity=activity, activity_type=kind,
            learning_objective=content["learning_objective"], educational_level="Primero básico",
            supports=content["supports"], content=content, status="draft", template_version="prueba-v1",
        )
        adaptation.reviewed_revision = adaptation.revision
        adaptation.reviewer = self.teacher
        adaptation.reviewed_at = timezone.now()
        adaptation.review_checks = dict.fromkeys(REVIEW_KEYS, True)
        adaptation.save()
        adaptation.status = "published"
        adaptation.save()
        activity.is_active = True
        activity.save(update_fields=["is_active"])
        activity.students.add(student or self.student)
        return activity, adaptation

    def request(self, user=None, **body):
        request = RequestFactory().post(f"/activities/{self.activity.pk}/runs/", body)
        request.user = user if user is not None else self.student
        return request

    def start(self, **overrides):
        data = {"request": self.request(), "activity_id": self.activity.pk, "request_key": uuid4()}
        data.update(overrides)
        return start_or_resume_run(**data)


class RunFixture(PublicationFixture, SourceFixture):
    def setUp(self):
        super().setUp()
        self.original = self.source()
        self.activity, self.adaptation = self.publication()


class RunTransactionFixture(PublicationFixture, SourceTransactionFixture):
    def setUp(self):
        super().setUp()
        self.teacher = self.owner
        self.teacher.groups.add(Group.objects.get_or_create(name="docente")[0])
        self.student = User.objects.create_user("estudiante.ejecuciones@aprendo.example")
        self.student.groups.add(Group.objects.get_or_create(name="estudiante")[0])
        for user in (self.teacher, self.student):
            EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        self.original = self.source()
        self.activity, self.adaptation = self.publication()
