"""Regresiones de navegación, formularios y semántica compartida."""
from html.parser import HTMLParser
from allauth.account.models import EmailAddress
from django import forms
from django.contrib.auth.models import Group
from django.contrib.admin.helpers import Fieldset
from django.template.loader import render_to_string
from django.test import TestCase, SimpleTestCase, override_settings
from django.urls import reverse
from accounts.models import User

class Markup(HTMLParser):
    def __init__(self, html):
        super().__init__(); self.nodes = []; self.feed(html)
    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))

@override_settings(SECURE_SSL_REDIRECT=False)
class AccessibilityNavigationTests(TestCase):
    def sign_in(self, role):
        user = User.objects.create_user(role + "@accesibilidad.example", "Clave-ficticia-2026")
        user.groups.add(Group.objects.get(name=role))
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        self.client.force_login(user)

    def test_public_help_and_map_have_landmarks_and_unique_ids(self):
        for name in ("account_login", "accessibility_help", "site_map"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            nodes = Markup(response.content.decode()).nodes
            ids = [a["id"] for _, a in nodes if "id" in a]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual(sum(t == "main" for t, _ in nodes), 1)
            self.assertEqual(sum(t == "h1" for t, _ in nodes), 1)
            self.assertContains(response, 'href="#contenido"')
            self.assertContains(response, 'lang="es-CL"')
            self.assertContains(response, "Mapa del sitio")

    def test_student_map_does_not_expose_teacher_actions(self):
        self.sign_in("estudiante")
        response = self.client.get(reverse("site_map"))
        self.assertContains(response, reverse("activities:list"))
        for name in ("activities:manage", "adaptations:list", "learning:results", "accounts:invitations"):
            self.assertNotContains(response, 'href="' + reverse(name) + '"')

    def test_teacher_has_consistent_navigation(self):
        self.sign_in("docente")
        for name in ("activities:upload", "accessibility_help", "site_map"):
            response = self.client.get(reverse(name))
            self.assertContains(response, 'aria-label="Navegación principal"')
            self.assertContains(response, reverse("activities:manage"))
            self.assertContains(response, reverse("accessibility_help"))
            self.assertIn("no-store", response.headers["Cache-Control"])

    @override_settings(DEBUG=False)
    def test_errors_offer_accessible_recovery(self):
        self.sign_in("estudiante")
        for url, code in ((reverse("activities:manage"), 403), ("/pagina-inexistente-spec06/", 404)):
            response = self.client.get(url)
            self.assertEqual(response.status_code, code)
            self.assertContains(response, "Volver al inicio", status_code=code)
            self.assertContains(response, 'id="contenido"', status_code=code)

    def test_invalid_login_has_summary_without_password_echo(self):
        response = self.client.post(reverse("account_login"), {"login": "invalido", "password": "secreto-no-visible"})
        self.assertContains(response, "data-error-summary")
        self.assertContains(response, 'href="#id_login"')
        self.assertContains(response, 'aria-invalid="true"')
        self.assertNotContains(response, "secreto-no-visible")

    def test_admin_search_has_spanish_label_and_keeps_active_filter(self):
        self.sign_in("administrador")
        admin = User.objects.get(email="administrador@accesibilidad.example")
        admin.is_staff = True
        admin.save(update_fields=["is_staff"])
        User.objects.create_user("busqueda-activa@accesibilidad.example")
        User.objects.create_user("busqueda-inactiva@accesibilidad.example", is_active=False)
        response = self.client.get(reverse("admin:accounts_user_changelist"),
                                   {"q": "busqueda-", "is_active__exact": "1"})
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('<span class="visually-hidden">Buscar</span>', html)
        self.assertNotIn('alt="Search"', html)
        nodes = Markup(html).nodes
        self.assertTrue(any(tag == "label" and attrs.get("for") == "searchbar" for tag, attrs in nodes))
        self.assertTrue(any(tag == "input" and attrs.get("name") == "is_active__exact"
                            and attrs.get("value") == "1" for tag, attrs in nodes))
        self.assertContains(response, "busqueda-activa@accesibilidad.example")
        self.assertNotContains(response, "busqueda-inactiva@accesibilidad.example")

    def test_admin_account_state_uses_spanish_text_and_keeps_sorting(self):
        self.sign_in("administrador")
        admin = User.objects.get(email="administrador@accesibilidad.example")
        admin.is_staff = True
        admin.save(update_fields=["is_staff"])
        User.objects.create_user("estado-activo@accesibilidad.example")
        User.objects.create_user("estado-inactivo@accesibilidad.example", is_active=False)
        response = self.client.get(reverse("admin:accounts_user_changelist"), {"q": "estado-", "o": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<td class="field-active_status">Sí</td>', html=True)
        self.assertContains(response, '<td class="field-active_status">No</td>', html=True)
        self.assertNotContains(response, 'alt="True"')
        self.assertNotContains(response, 'alt="False"')
        self.assertEqual([user.is_active for user in response.context["cl"].result_list], [False, True])

class AccessibleFormTests(SimpleTestCase):
    def test_admin_group_errors_render_once_for_single_and_multiple_field_rows(self):
        class Example(forms.Form):
            roles = forms.MultipleChoiceField(label="Roles", choices=[("docente", "Docente")],
                widget=forms.CheckboxSelectMultiple, help_text="Selecciona un rol.")
            name = forms.CharField(label="Nombre")
        for fields in (("roles",), (("roles", "name"),)):
            with self.subTest(fields=fields):
                form = Example({})
                self.assertFalse(form.is_valid())
                html = render_to_string("admin/includes/fieldset.html", {
                    "fieldset": Fieldset(form, fields=fields)})
                nodes = Markup(html).nodes
                ids = [attrs["id"] for _, attrs in nodes if "id" in attrs]
                self.assertEqual(ids.count("id_roles_error"), 1)
                self.assertEqual(len(ids), len(set(ids)))
                group = next(attrs for tag, attrs in nodes if tag == "fieldset"
                             and "id_roles_error" in attrs.get("aria-describedby", "").split())
                self.assertIn("id_roles_helptext", group["aria-describedby"].split())
                if isinstance(fields[0], tuple):
                    self.assertEqual(ids.count("id_name_error"), 1)

    def test_admin_plain_field_errors_remain_present_once(self):
        class Example(forms.Form):
            name = forms.CharField(label="Nombre")
        form = Example({})
        self.assertFalse(form.is_valid())
        html = render_to_string("admin/includes/fieldset.html", {
            "fieldset": Fieldset(form, fields=("name",))})
        nodes = Markup(html).nodes
        self.assertEqual(sum(attrs.get("id") == "id_name_error" for _, attrs in nodes), 1)
        field = next(attrs for tag, attrs in nodes if tag == "input" and attrs.get("name") == "name")
        self.assertIn("id_name_error", field["aria-describedby"].split())

    def test_grouped_errors_and_help_are_associated(self):
        class Example(forms.Form):
            choices = forms.MultipleChoiceField(label="Estudiantes", choices=[("uno", "Persona uno")],
                widget=forms.CheckboxSelectMultiple, help_text="Elige al menos una persona.")
        form = Example({})
        self.assertFalse(form.is_valid())
        html = render_to_string("shared/form_fields.html", {"form": form})
        for expected in ("<fieldset", "<legend", 'id="id_choices_error"', 'id="id_choices_helptext"', "aria-describedby", 'href="#id_choices"'):
            self.assertIn(expected, html)

    def test_status_messages_preserve_list_semantics(self):
        html = render_to_string("base.html", {"messages": ["Operación completada."]})
        nodes = Markup(html).nodes
        self.assertIn(("div", {"role": "status"}), nodes)
        self.assertIn(("ul", {"class": "messages"}), nodes)
        self.assertFalse(any(tag in ("ul", "ol") and attrs.get("role") == "status" for tag, attrs in nodes))

    def test_shared_reader_has_one_entry_and_native_keyboard_selection(self):
        html = render_to_string("base.html")
        nodes = Markup(html).nodes
        ids = [attrs["id"] for _, attrs in nodes if "id" in attrs]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids.count("speech-toggle"), 1)
        self.assertIn(("select", {"id": "speech-choice", "aria-describedby": "speech-help"}), nodes)
        toggle = next(attrs for _, attrs in nodes if attrs.get("id") == "speech-toggle")
        self.assertEqual(toggle["aria-controls"], "speech-picker")
        self.assertEqual(toggle["aria-pressed"], "false")
        for tag, attrs in nodes:
            if "aria-labelledby" in attrs:
                for reference in attrs["aria-labelledby"].split():
                    self.assertIn(reference, ids)
        self.assertIn("speech-selector.js", html)
