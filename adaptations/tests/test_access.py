from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User


@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False)
class FoundationAccessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("base.spec04@aprendo.example")
        self.email = EmailAddress.objects.create(
            user=self.user, email=self.user.email, primary=True, verified=True,
        )
        self.urls = [reverse("adaptations:list"), reverse("learning:results")]

    def assign(self, *roles):
        self.user.groups.set(Group.objects.filter(name__in=roles))

    def test_visitante_pasa_por_inicio_de_sesion(self):
        for url in self.urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(reverse("account_login")))

    def test_docente_y_administrador_verificados_acceden_sin_configurar_ia(self):
        self.client.force_login(self.user)
        for role in ("docente", "administrador"):
            self.assign(role)
            for url in self.urls:
                with self.subTest(role=role, url=url):
                    response = self.client.get(url)
                    self.assertContains(response, "Propuestas guardadas" if url == reverse("adaptations:list") else "Últimas ejecuciones")
                    self.assertIn("no-store", response.headers["Cache-Control"])

    def test_estudiante_sin_grupo_y_roles_en_conflicto_no_acceden(self):
        self.client.force_login(self.user)
        for roles in ((), ("estudiante",), ("estudiante", "docente")):
            self.assign(*roles)
            for url in self.urls:
                with self.subTest(roles=roles, url=url):
                    self.assertEqual(self.client.get(url).status_code, 403)

    def test_docente_sin_verificar_ve_verificacion_y_no_la_herramienta(self):
        self.assign("docente")
        self.email.verified = False
        self.email.save(update_fields=["verified"])
        self.client.force_login(self.user)
        for url in self.urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertTemplateUsed(response, "account/verified_email_required.html")
                self.assertNotContains(response, "Volver a gestionar actividades")

    def test_retirar_rol_revoca_acceso_con_la_sesion_abierta(self):
        self.assign("docente")
        self.client.force_login(self.user)
        for url in self.urls:
            self.assertEqual(self.client.get(url).status_code, 200)
        self.assign()
        for url in self.urls:
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_cuenta_inactiva_no_conserva_acceso(self):
        self.assign("docente")
        self.client.force_login(self.user)
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        for url in self.urls:
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_las_pantallas_base_solo_admiten_lectura(self):
        self.assign("docente")
        self.client.force_login(self.user)
        for url in self.urls:
            self.assertEqual(self.client.post(url, {}).status_code, 405)
