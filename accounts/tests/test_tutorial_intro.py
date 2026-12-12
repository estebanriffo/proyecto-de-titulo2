"""Aviso duradero, ligado a la cuenta y autorizado por POST con CSRF."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils.crypto import salted_hmac
from accounts.models import User
from accounts.tutorials import tutorial_for_view, adaptive_activity_tutorial

@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False,
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class TutorialIntroTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user("intro@tutorial.example","Clave-ficticia-2026")
        self.user.groups.add(Group.objects.get(name="estudiante"))
        self.email=EmailAddress.objects.create(user=self.user,email=self.user.email,primary=True,verified=True)
        self.client.force_login(self.user)
        self.url=reverse("accounts:tutorial_intro")
        self.scope=salted_hmac("aamr.form-user",str(self.user.pk)).hexdigest()

    def claim(self,client=None,scope=None):
        return (client or self.client).post(self.url,HTTP_X_FORM_USER=self.scope if scope is None else scope)

    def test_page_get_does_not_mark_and_includes_intro_only_until_claimed(self):
        first=self.client.get(reverse("accounts:authorized"))
        self.assertContains(first,'id="tutorial-intro"')
        self.user.refresh_from_db();self.assertFalse(self.user.tutorial_intro_seen)
        self.assertTrue(self.claim().json()["show"])
        self.assertNotContains(self.client.get(reverse("accounts:authorized")),'id="tutorial-intro"')
        self.assertContains(self.client.get(reverse("accounts:authorized")),'id="tutorial-toggle"')

    def test_once_per_account_across_sessions_and_clients(self):
        self.assertTrue(self.claim().json()["show"])
        self.client.logout();self.client.force_login(self.user)
        self.assertFalse(self.claim().json()["show"])
        other_browser=Client();other_browser.force_login(self.user)
        self.assertFalse(self.claim(other_browser).json()["show"])
        self.user.refresh_from_db();self.assertTrue(self.user.tutorial_intro_seen)

    def test_another_account_has_independent_intro(self):
        self.claim()
        other=User.objects.create_user("otra.intro@tutorial.example")
        other.groups.add(Group.objects.get(name="estudiante"))
        EmailAddress.objects.create(user=other,email=other.email,primary=True,verified=True)
        self.client.force_login(other)
        self.assertTrue(self.claim(scope=salted_hmac("aamr.form-user",str(other.pk)).hexdigest()).json()["show"])

    def test_get_and_head_do_not_consume_intro(self):
        self.assertEqual(self.client.get(self.url).status_code,405)
        self.assertEqual(self.client.head(self.url).status_code,405)
        self.user.refresh_from_db();self.assertFalse(self.user.tutorial_intro_seen)

    def test_anonymous_and_unverified_accounts_are_not_marked(self):
        self.assertEqual(self.claim(Client()).status_code,401)
        self.email.verified=False;self.email.save()
        self.assertEqual(self.claim().status_code,403)
        self.assertNotContains(self.client.get(reverse("accounts:authorized")),'id="tutorial-panel"')
        self.user.refresh_from_db();self.assertFalse(self.user.tutorial_intro_seen)

    def test_role_revocation_or_conflict_does_not_consume_intro(self):
        self.user.groups.add(Group.objects.get(name="docente"))
        self.assertEqual(self.claim().status_code,403)
        self.user.groups.clear()
        self.assertEqual(self.claim().status_code,403)
        self.user.refresh_from_db();self.assertFalse(self.user.tutorial_intro_seen)

    def test_account_changed_or_client_id_cannot_mark_another_user(self):
        self.assertEqual(self.claim(scope="wrong-account").status_code,403)
        self.user.refresh_from_db();self.assertFalse(self.user.tutorial_intro_seen)
        other=User.objects.create_user("no.marcar@tutorial.example")
        response=self.client.post(self.url,{"user_id":other.pk},HTTP_X_FORM_USER=self.scope)
        self.assertTrue(response.json()["show"])
        other.refresh_from_db();self.assertFalse(other.tutorial_intro_seen)

    def test_post_requires_valid_csrf_and_never_caches_or_returns_personal_data(self):
        secure=Client(enforce_csrf_checks=True,HTTP_HOST="127.0.0.1")
        secure.force_login(self.user)
        self.assertEqual(self.claim(secure).status_code,403)
        token=secure.get(reverse("accounts:form_session_status")).json()["csrf_token"]
        response=secure.post(self.url,HTTP_X_CSRFTOKEN=token,HTTP_X_FORM_USER=self.scope)
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.json()["show"])
        self.assertIn("no-store",response.headers["Cache-Control"])
        self.assertNotContains(response,self.user.email)
        self.assertNotContains(response,self.user.password)

    def test_every_supported_page_has_a_specific_guide_and_only_one_panel(self):
        student=["accounts:authorized","activities:list","activities:play","accounts:progress","accounts:assistant","accounts:support","accessibility_help","site_map"]
        teacher=["accounts:authorized","activities:manage","activities:upload","activities:play","adaptations:list","adaptations:new","adaptations:source","adaptations:editor","adaptations:publish","adaptations:example_preview","adaptations:source_preview","adaptations:draft_preview","learning:results","learning:student_history","learning:analysis_status","accounts:invitations","accounts:assistant","accounts:support","accessibility_help","site_map"]
        for role,names in (("estudiante",student),("docente",teacher)):
            for name in names:
                with self.subTest(role=role,page=name):
                    guide=tutorial_for_view(name,role)
                    self.assertTrue(guide and guide["paragraphs"])
                    if name!="accounts:authorized":self.assertNotEqual(guide["title"],tutorial_for_view("accounts:authorized",role)["title"])
        for name in ("accounts:authorized","activities:list","accounts:progress","accounts:assistant","accounts:support","site_map","accessibility_help"):
            response=self.client.get(reverse(name))
            self.assertEqual(response.content.decode().count('id="tutorial-panel"'),1)
            self.assertEqual(response.content.decode().count('id="tutorial-toggle"'),1)

    def test_student_never_gets_teacher_guides(self):
        for page in ("activities:manage","activities:upload","adaptations:source","adaptations:editor","adaptations:publish","learning:results","learning:analysis_status","accounts:invitations"):
            self.assertIsNone(tutorial_for_view(page,"estudiante"))
        self.assertIsNone(tutorial_for_view("accounts:progress","docente"))
        self.assertIsNone(tutorial_for_view("adaptations:generate","docente"))

    def test_runtime_guide_only_describes_enabled_supports(self):
        guide=adaptive_activity_tutorial({"supports":{"graded_hints":True}})
        text=str(guide)
        self.assertIn("Pedir una pista",text)
        self.assertNotIn("Ver ejemplo abre",text)
        self.assertNotIn("Leer consigna en voz alta y",text)

@override_settings(SECURE_SSL_REDIRECT=False)
class TutorialIntroConcurrencyTests(TransactionTestCase):
    def test_two_tabs_receive_only_one_permission_to_display(self):
        user=User.objects.create_user("dos.pestanas@tutorial.example")
        user.groups.add(Group.objects.get_or_create(name="estudiante")[0])
        EmailAddress.objects.create(user=user,email=user.email,primary=True,verified=True)
        clients=[Client(),Client()]
        for client in clients:client.force_login(user)
        barrier=Barrier(2)
        scope=salted_hmac("aamr.form-user",str(user.pk)).hexdigest()
        def claim(client):
            try:
                barrier.wait(timeout=10)
                return client.post(reverse("accounts:tutorial_intro"),HTTP_X_FORM_USER=scope).json()["show"]
            finally:connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertEqual(sorted(executor.map(claim,clients)),[False,True])
        user.refresh_from_db();self.assertTrue(user.tutorial_intro_seen)
