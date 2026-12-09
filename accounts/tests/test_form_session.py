from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from accounts.models import User


@override_settings(SECURE_SSL_REDIRECT=False)
class FormSessionTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user("sesion@aprendo.example", "Clave-ficticia-2026")
        self.user.groups.add(Group.objects.get(name="docente"))
        self.email=EmailAddress.objects.create(user=self.user,email=self.user.email,primary=True,verified=True)
        self.url=reverse("accounts:form_session_status")

    def test_anonymous_returns_401_without_redirect_or_identity(self):
        response=self.client.get(self.url)
        self.assertEqual(response.status_code,401)
        self.assertEqual(response.json(),{"state":"signed_out"})
        self.assertNotIn("Location",response.headers)
        self.assertIn("no-store",response.headers["Cache-Control"])

    def test_verified_user_receives_fresh_csrf_without_personal_data(self):
        self.client.force_login(self.user)
        response=self.client.get(self.url)
        self.assertEqual(response.status_code,200)
        self.assertRegex(response.json()["csrf_token"],r"^[A-Za-z0-9]{64}$")
        self.assertNotContains(response,self.user.email)
        self.assertNotContains(response,self.user.password)
        self.assertIn("no-store",response.headers["Cache-Control"])

    def test_reauthentication_preserves_identity_scope_and_refreshes_csrf(self):
        self.client.force_login(self.user)
        first=self.client.get(self.url).json()
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)
        self.client.force_login(self.user)
        second=self.client.get(self.url).json()
        self.assertEqual(first["user_scope"],second["user_scope"])
        self.assertNotEqual(first["csrf_token"],second["csrf_token"])

    def test_other_account_has_different_identity_scope(self):
        self.client.force_login(self.user)
        first=self.client.get(self.url).json()["user_scope"]
        other=User.objects.create_user("otra.sesion@aprendo.example")
        EmailAddress.objects.create(user=other,email=other.email,primary=True,verified=True)
        self.client.force_login(other)
        self.assertNotEqual(first,self.client.get(self.url).json()["user_scope"])

    def test_unverified_account_is_blocked(self):
        self.email.verified=False;self.email.save()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url).status_code,403)

    def test_status_token_passes_csrf_for_post(self):
        client=Client(enforce_csrf_checks=True,HTTP_HOST="127.0.0.1")
        client.force_login(self.user)
        token=client.get(self.url).json()["csrf_token"]
        # Correo inválido: valida el token sin enviar ningún correo.
        response=client.post(reverse("accounts:invitations"),{"email":"invalido","csrfmiddlewaretoken":token})
        self.assertEqual(response.status_code,200)
        self.assertContains(response,"Revisa el formulario")

    def test_endpoint_only_allows_read_requests(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url).status_code,405)
