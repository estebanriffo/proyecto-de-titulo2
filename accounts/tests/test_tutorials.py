"""Tutoriales por rol y páginas sin funciones futuras ni escrituras de negocio."""
from html.parser import HTMLParser
from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse
from accounts.models import User

class MainMarkup(HTMLParser):
    def __init__(self, html):
        super().__init__(); self.main = False; self.controls = []; self.feed(html)
    def handle_starttag(self, tag, attrs):
        if tag == "main": self.main = True
        if self.main: self.controls.append((tag, dict(attrs)))
    def handle_endtag(self, tag):
        if tag == "main": self.main = False

@override_settings(SECURE_SSL_REDIRECT=False, GEMINI_ENABLED=False,
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class TutorialTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.users = {}
        for name, roles in {"student": ["estudiante"], "teacher": ["docente"],
                            "admin": ["administrador"], "pending": [],
                            "conflict": ["estudiante", "docente"], "unverified": ["estudiante"]}.items():
            user = User.objects.create_user(name + "@tutorial.example", "Clave-ficticia-2026")
            user.groups.set(Group.objects.filter(name__in=roles))
            EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=name != "unverified")
            cls.users[name] = user

    def login(self, name):
        self.client.force_login(self.users[name])

    def test_student_overview_is_scoped_to_own_functions(self):
        self.login("student")
        response = self.client.get(reverse("accounts:authorized"))
        titles = " ".join(response.context["tutorial"]["paragraphs"])
        for title in ("Actividades", "Mi progreso", "Soporte", "Configuración", "Escuchar los textos"):
            self.assertIn(title, titles)
        for title in ("Adaptar actividades", "Gestionar actividades", "Revisar resultados", "Enviar invitaciones"):
            self.assertNotIn(title, titles)
        self.assertContains(response, "data-open-tutorial")
        self.assertContains(response, 'aria-label="Tutorial de esta página"')
        self.assertContains(response, 'id="tutorial-toggle"')

    def test_teacher_overview_describes_existing_tools(self):
        self.login("teacher")
        response = self.client.get(reverse("accounts:authorized"))
        titles = " ".join(response.context["tutorial"]["paragraphs"])
        for title in ("Adaptar actividades", "Gestionar actividades", "Revisar resultados", "Enviar invitaciones"):
            self.assertIn(title, titles)
        self.assertNotIn("Mi progreso", titles)
        self.assertContains(response, "requiere revisión docente")

    def test_progress_is_for_students_only(self):
        self.login("student")
        self.assertContains(self.client.get(reverse("accounts:progress")), "Todavía no tienes prácticas registradas.")
        self.login("teacher")
        self.assertEqual(self.client.get(reverse("accounts:progress")).status_code, 403)

    def test_progress_has_own_summary_without_interactive_exercises(self):
        self.login("student")
        for name in ("progress",):
            with self.subTest(section=name):
                response = self.client.get(reverse("accounts:" + name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Tus prácticas recientes")
                self.assertNotContains(response, "solo contiene su tutorial")
                self.assertContains(response, "site-footer")
                self.assertContains(response, "Navegación principal")
                markup = MainMarkup(response.content.decode()).controls
                self.assertFalse(any(tag in ("form", "textarea", "canvas", "iframe", "input") for tag, _ in markup))
                ids = [a["id"] for _, a in markup if "id" in a]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertEqual(sum(tag == "h1" for tag, _ in markup), 1)

    def test_common_sections_have_role_specific_help(self):
        for role, help_text in (("student", "a tu docente"), ("teacher", "al administrador de tu institución")):
            self.login(role)
            for name in ("support",):
                response = self.client.get(reverse("accounts:" + name))
                self.assertContains(response, help_text)

    def test_links_and_map_match_role_and_current_page(self):
        for user in ("student", "teacher"):
            self.login(user)
            response = self.client.get(reverse("site_map"))
            for name in ("support",):
                self.assertContains(response, 'href="' + reverse("accounts:" + name) + '"')
            check = self.assertContains if user == "student" else self.assertNotContains
            check(response, 'href="' + reverse("accounts:progress") + '"')
            response = self.client.get(reverse("accounts:support"))
            self.assertContains(response, 'aria-current="page"')

    def test_pending_and_conflicting_roles_cannot_open_sections(self):
        for user in ("pending", "conflict"):
            self.login(user)
            for name in ("progress", "support"):
                with self.subTest(user=user, section=name):
                    self.assertEqual(self.client.get(reverse("accounts:" + name)).status_code, 403)
            self.assertNotContains(self.client.get(reverse("accounts:authorized"), follow=True), "data-open-tutorial")

    def test_anonymous_users_are_redirected_to_login(self):
        for name in ("progress", "support"):
            response = self.client.get(reverse("accounts:" + name))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("account_login"), response.url)

    def test_unverified_users_cannot_read_tutorial_sections(self):
        self.login("unverified")
        for name in ("progress", "support"):
            response = self.client.get(reverse("accounts:" + name))
            self.assertTemplateUsed(response, "account/verified_email_required.html")
            self.assertNotContains(response, 'id="tutorial-panel"')

    def test_tutorial_role_cannot_be_chosen_in_query_string(self):
        self.login("student")
        response = self.client.get(reverse("accounts:support"), {"role": "docente"})
        self.assertContains(response, "a tu docente")
        self.assertNotContains(response, "al administrador de tu institución")

    def test_role_revocation_applies_on_next_request(self):
        self.login("student")
        url = reverse("accounts:progress")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.users["student"].groups.clear()
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_pages_are_read_only_and_never_cached(self):
        self.login("student")
        for name in ("progress",):
            url = reverse("accounts:" + name)
            self.assertEqual(self.client.post(url, {"message": "No enviar"}).status_code, 405)
            response = self.client.head(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, b"")
            self.assertIn("no-store", response.headers["Cache-Control"])

    def test_guide_is_concise_and_has_no_step_controls(self):
        from accounts.tutorials import tutorial_for_view
        self.login("student")
        response = self.client.get(reverse("accounts:authorized"))
        self.assertNotContains(response, 'id="tutorial-section"')
        self.assertNotContains(response, "data-tutorial-next")
        self.assertNotContains(response, "data-tutorial-previous")
        for role in ("estudiante", "docente"):
            for name in ("accounts:authorized", "accounts:support", "activities:play"):
                text = " ".join(tutorial_for_view(name, role)["paragraphs"])
                self.assertLess(len(text.split()), 100)

    def test_plain_text_fallback_is_present_without_javascript(self):
        self.login("student")
        response = self.client.get(reverse("accounts:authorized"))
        self.assertContains(response, "<noscript><section")
        self.assertContains(response, 'id="tutorial-fallback-title"')
        self.assertContains(response, 'aria-controls="tutorial-panel"')

    def test_removed_assistant_is_not_linked_or_accessible(self):
        for user in ("student", "teacher"):
            self.login(user)
            for route in ("accounts:authorized", "site_map", "accessibility_help"):
                response = self.client.get(reverse(route))
                self.assertNotContains(response, "Asistente de inteligencia artificial")
                self.assertNotContains(response, "/accounts/assistant/")
            self.assertEqual(self.client.get("/accounts/assistant/").status_code, 404)
