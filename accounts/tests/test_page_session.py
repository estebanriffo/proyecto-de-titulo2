"""Identidad de páginas abiertas y autorización independiente de la interfaz."""
from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import User


@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False,
                   EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class PageSessionTests(TestCase):
    def setUp(self):
        self.teacher = self.user('docente', 'docente')
        self.student = self.user('alumno', 'estudiante')
        self.status_url = reverse('accounts:form_session_status')

    def user(self, name, role):
        user = User.objects.create_user(name + '@sesiones.example', 'Clave-ficticia-2026')
        user.groups.add(Group.objects.get(name=role))
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        return user

    def scope(self):
        response = self.client.get(self.status_url)
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_page_identity_changes_for_account_and_permissions_without_changing_form_identity(self):
        self.client.force_login(self.teacher)
        before = self.scope()
        self.teacher.groups.set([Group.objects.get(name='estudiante')])
        after = self.scope()
        self.assertEqual(before['user_scope'], after['user_scope'])
        self.assertNotEqual(before['page_scope'], after['page_scope'])
        self.client.force_login(self.student)
        self.assertNotEqual(after['page_scope'], self.scope()['page_scope'])

    def test_same_account_can_reauthenticate_without_discarding_open_form(self):
        self.client.force_login(self.teacher)
        before = self.scope()
        self.client.logout()
        self.assertEqual(self.client.get(self.status_url).status_code, 401)
        self.client.force_login(self.teacher)
        after = self.scope()
        self.assertEqual(before['page_scope'], after['page_scope'])
        self.assertNotEqual(before['csrf_token'], after['csrf_token'])

    def test_superuser_permission_change_also_changes_page_identity(self):
        self.client.force_login(self.teacher)
        before = self.scope()['page_scope']
        self.teacher.is_superuser = True
        self.teacher.save(update_fields=['is_superuser'])
        self.assertNotEqual(before, self.scope()['page_scope'])

    def test_student_cannot_open_or_post_teacher_sections_after_switching_account(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.teacher)
        old_page = client.get(reverse('adaptations:list'))
        self.assertEqual(old_page.status_code, 200)
        old_scope = old_page.context['page_session_scope']
        client.force_login(self.student)
        status = client.get(self.status_url).json()
        self.assertNotEqual(old_scope, status['page_scope'])
        for name in ('activities:manage', 'activities:upload', 'adaptations:list', 'adaptations:new',
                     'learning:results', 'accounts:invitations', 'admin:index'):
            with self.subTest(name=name):
                url = reverse(name)
                self.assertEqual(client.get(url).status_code, 403)
                self.assertIn(client.post(url, {}, HTTP_X_CSRFTOKEN=status['csrf_token']).status_code, (403, 405))
        home = client.get(reverse('accounts:authorized'))
        self.assertContains(home, 'Tu espacio para aprender a tu ritmo.')
        for name in ('activities:manage', 'adaptations:list', 'learning:results', 'accounts:invitations'):
            self.assertNotContains(home, 'href="' + reverse(name) + '"')
        self.assertEqual(len(mail.outbox), 0)

    def test_configuration_is_shared_with_admin_without_exposing_identity_in_status(self):
        for user, name in ((self.teacher, 'accounts:authorized'),
                           (self.student, 'accounts:authorized'),
                           (self.user('admin', 'administrador'), 'admin:index')):
            with self.subTest(name=name, user=user.pk):
                self.client.force_login(user)
                page = self.client.get(reverse(name))
                status = self.scope()
                self.assertContains(page, 'id="page-session-config"')
                self.assertContains(page, 'data-page-scope="' + status['page_scope'] + '"')
                self.assertContains(page, 'accounts/page-session.js')
                self.assertIn('no-store', page['Cache-Control'])
                self.assertNotIn(user.email, str(status))
                self.assertNotIn('docente', str(status))
        self.client.logout()
        self.assertContains(self.client.get(reverse('account_login')), 'data-page-scope=""')

    def test_unverified_or_inactive_account_never_unlocks_a_page(self):
        self.client.force_login(self.teacher)
        EmailAddress.objects.filter(user=self.teacher).update(verified=False)
        self.assertEqual(self.client.get(self.status_url).status_code, 403)
        self.teacher.is_active = False
        self.teacher.save(update_fields=['is_active'])
        self.assertIn(self.client.get(self.status_url).status_code, (401, 403))
