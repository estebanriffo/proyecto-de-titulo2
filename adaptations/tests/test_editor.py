import json
from copy import deepcopy

from allauth.account.models import EmailAddress
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client, override_settings
from django.urls import reverse

from adaptations.editor_forms import DraftEditorForm
from adaptations.models import ActivityAdaptation
from adaptations.services.editing import save_draft
from .content_fixtures import activity_content
from .test_adaptations import AdaptationFixture


def form_data(draft):
    form = DraftEditorForm(draft=draft)
    return {name: form[name].value() for name in form.fields}


@override_settings(SECURE_SSL_REDIRECT=False)
class EditorTests(AdaptationFixture):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.teacher)

    def edit_url(self, draft):
        return reverse("adaptations:editor", args=[draft.pk])

    def api_url(self, draft):
        return reverse("adaptations:state", args=[draft.pk])

    def payload(self, draft, **changes):
        data = {"revision": draft.revision, "content": deepcopy(draft.content), "educational_level": draft.educational_level}
        data.update(changes)
        return data

    def test_edita_los_cuatro_formatos_y_conserva_fuente_identidad_y_plantilla(self):
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            with self.subTest(kind=kind):
                draft = self.draft(activity_type=kind, content=activity_content(kind), template_version="1.0.2")
                original_snapshot = deepcopy(draft.input_snapshot)
                data = form_data(draft)
                data.update(title="Título revisado", item_0_prompt="Consigna revisada", item_0_hint_0="Piensa en el criterio.",
                    worked_example="Una pera pertenece a las frutas.", learning_objective="Reconocer relaciones.", educational_level="Segundo básico")
                response = self.client.post(self.edit_url(draft), data)
                self.assertEqual(response.status_code, 302)
                draft.refresh_from_db()
                self.assertEqual(draft.revision, 2)
                self.assertEqual(draft.content["items"][0]["prompt"], data["item_0_prompt"])
                self.assertEqual(draft.content["items"][0]["hints"], ["Piensa en el criterio."])
                self.assertEqual(draft.learning_objective, "Reconocer relaciones.")
                self.assertEqual(draft.educational_level, "Segundo básico")
                self.assertEqual(draft.input_snapshot, original_snapshot)
                self.assertEqual(draft.template_version, "1.0.2")
                self.assertIsNone(draft.activity_id)
                self.assertEqual(draft.status, "draft")
        self.original.refresh_from_db()
        self.assertEqual(self.original.normalized_content["paragraphs"], ["Clasificar animales."])
        with self.original.original_file.open("rb") as original:
            self.assertEqual(original.read(), self.content)

    def test_compara_original_y_texto_revisado_con_objetivo_inicial(self):
        draft = self.draft(input_snapshot={"reviewed_text": "Texto educativo seleccionado.", "learning_objective": "Objetivo antes de adaptar."})
        response = self.client.get(self.edit_url(draft))
        for text in ("Clasificar animales.", "Texto educativo seleccionado.", "Objetivo antes de adaptar.", "Propuesta editable", "Guardar borrador"):
            self.assertContains(response, text)
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_cambiar_soluciones_y_etiquetas_con_formulario(self):
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            with self.subTest(kind=kind):
                draft = self.draft(activity_type=kind, content=activity_content(kind))
                data = form_data(draft)
                if kind == "relacionar":
                    data.update(item_0_solution_0="frutas", item_0_solution_1="animales", item_0_right_0="Animales del campo")
                elif kind == "clasificar":
                    data.update(item_0_solution_0="frutas", item_0_categories_0="Animales del campo")
                elif kind == "elegir":
                    data.update(item_0_solution="frutas", item_0_options_0="Animales del campo")
                else:
                    data.update(item_0_solution_0="paso_3", item_0_solution_2="paso_1", item_0_elements_0="Preparar el suelo")
                form = DraftEditorForm(data, draft=draft)
                self.assertTrue(form.is_valid(), form.errors)
                self.assertNotEqual(form.cleaned_data["content"], draft.content)
                result = save_draft(user=self.teacher, adaptation_id=draft.pk, revision=draft.revision,
                    content=form.cleaned_data["content"], educational_level=form.cleaned_data["educational_level"])
                self.assertEqual(result.revision, 2)

    def test_soluciones_invalidas_en_cuatro_formatos_conservan_revision_y_rubrica(self):
        cases = [("relacionar", {"item_0_solution_0": "animales", "item_0_solution_1": "animales"}),
            ("clasificar", {"item_0_solution_0": "ajeno"}), ("elegir", {"item_0_solution": "ajeno"}),
            ("ordenar", {"item_0_solution_0": "paso_1", "item_0_solution_1": "paso_1"})]
        for kind, changes in cases:
            with self.subTest(kind=kind):
                draft = self.draft(activity_type=kind, content=activity_content(kind))
                self.review(draft)
                original = deepcopy(draft.content)
                response = self.client.post(self.edit_url(draft), {**form_data(draft), **changes})
                self.assertEqual(response.status_code, 400)
                self.assertContains(response, "No se guardaron los cambios", status_code=400)
                draft.refresh_from_db()
                self.assertEqual(draft.content, original)
                self.assertEqual(draft.reviewed_revision, 1)

    def test_cambios_invalidan_rubrica_y_guardado_sin_cambios_la_conserva(self):
        draft = self.draft()
        self.review(draft)
        self.client.post(self.edit_url(draft), form_data(draft))
        draft.refresh_from_db()
        self.assertEqual(draft.revision, 1)
        self.assertEqual(draft.reviewed_revision, 1)
        data = form_data(draft)
        data.update(supports=["worked_examples", "graded_hints"], educational_level="Tercero básico")
        self.assertEqual(self.client.post(self.edit_url(draft), data).status_code, 302)
        draft.refresh_from_db()
        self.assertEqual(draft.revision, 2)
        self.assertIsNone(draft.reviewed_revision)
        self.assertIsNone(draft.reviewer_id)
        self.assertIsNone(draft.reviewed_at)
        self.assertEqual(draft.review_checks, {})
        self.assertTrue(draft.content["supports"]["graded_hints"])

    def test_recupera_en_otra_sesion_y_deduplica_reenvio_por_revision(self):
        draft = self.draft()
        data = form_data(draft)
        data["title"] = "Contenido persistido"
        self.assertEqual(self.client.post(self.edit_url(draft), data).status_code, 302)
        self.assertEqual(self.client.post(self.edit_url(draft), data).status_code, 409)
        other_session = Client()
        other_session.force_login(self.teacher)
        response = other_session.get(self.edit_url(draft))
        self.assertEqual(response.context["form"]["title"].value(), "Contenido persistido")
        self.assertEqual(response.context["form"]["revision"].value(), 2)

    def test_conflicto_preserva_formulario_sin_sustituir_revision_oculta(self):
        draft = self.draft()
        data = form_data(draft)
        data["title"] = "Mis cambios pendientes"
        content = deepcopy(draft.content)
        content["title"] = "Cambio de otra sesión"
        save_draft(user=self.teacher, adaptation_id=draft.pk, revision=1, content=content, educational_level=draft.educational_level)
        response = self.client.post(self.edit_url(draft), data)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.context["form"]["title"].value(), "Mis cambios pendientes")
        self.assertEqual(str(response.context["form"]["revision"].value()), "1")
        self.assertTrue(response.context["has_unsaved_changes"])
        draft.refresh_from_db()
        self.assertEqual(draft.content["title"], "Cambio de otra sesión")

    def test_api_actualiza_con_validacion_canonica_y_detecta_conflicto(self):
        draft = self.draft()
        payload = self.payload(draft)
        payload["content"]["title"] = "Editado mediante API"
        response = self.client.post(self.api_url(draft), json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["revision"], 2)
        self.assertNotIn("content", response.json())
        self.assertIn("no-store", response.headers["Cache-Control"])
        response = self.client.post(self.api_url(draft), json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["code"], "revision_conflict")
        self.assertEqual(self.client.get(self.api_url(draft)).json()["revision"], 2)

    def test_api_rechaza_campos_de_identidad_codigo_tipos_y_claves_duplicadas(self):
        draft = self.draft()
        for changes in ({"owner_id": self.other.pk}, {"revision": True}, {"revision": 0}, {"revision": "1"},
            {"educational_level": 3}, {"educational_level": ""}, {"educational_level": "x" * 121}):
            with self.subTest(changes=changes):
                response = self.client.post(self.api_url(draft), json.dumps(self.payload(draft, **changes)), content_type="application/json")
                self.assertEqual(response.status_code, 400)
        payload = self.payload(draft)
        payload["content"]["title"] = '<script>alert("x")</script>'
        self.assertEqual(self.client.post(self.api_url(draft), json.dumps(payload), content_type="application/json").status_code, 400)
        self.assertEqual(self.client.post(self.api_url(draft), '{"revision":1,"revision":2}', content_type="application/json").status_code, 400)
        self.assertEqual(self.client.post(self.api_url(draft), {"revision": 1}).status_code, 415)
        draft.refresh_from_db()
        self.assertEqual(draft.revision, 1)

    def test_html_y_api_exigen_propietario_rol_verificacion_y_cuenta_habilitada(self):
        draft = self.draft()
        for user, expected in ((self.other, 404), (self.student, 403), (self.admin, 200)):
            with self.subTest(user=user.pk):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.edit_url(draft)).status_code, expected)
                self.assertEqual(self.client.get(self.api_url(draft)).status_code, expected)
                if user != self.admin:
                    self.assertEqual(self.client.post(self.edit_url(draft), form_data(draft)).status_code, expected)
                    self.assertEqual(self.client.post(self.api_url(draft), json.dumps(self.payload(draft)), content_type="application/json").status_code, expected)
        self.client.force_login(self.teacher)
        EmailAddress.objects.filter(user=self.teacher).update(verified=False)
        self.assertTemplateUsed(self.client.get(self.edit_url(draft)), "account/verified_email_required.html")
        self.assertEqual(self.client.post(self.api_url(draft), json.dumps(self.payload(draft)), content_type="application/json").status_code, 403)
        self.teacher.is_active = False
        self.teacher.save()
        self.assertEqual(self.client.get(self.edit_url(draft)).status_code, 302)
        with self.assertRaises(PermissionDenied):
            save_draft(user=self.teacher, adaptation_id=draft.pk, **self.payload(draft))

    def test_csrf_html_y_api_y_revocacion_con_sesion_abierta(self):
        draft = self.draft()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.teacher)
        self.assertEqual(client.post(self.edit_url(draft), form_data(draft)).status_code, 403)
        self.assertEqual(client.post(self.api_url(draft), json.dumps(self.payload(draft)), content_type="application/json").status_code, 403)
        client.get(self.edit_url(draft))
        token = client.cookies["csrftoken"].value
        payload = self.payload(draft)
        payload["content"]["title"] = "Con CSRF válido"
        self.assertEqual(client.post(self.api_url(draft), json.dumps(payload), content_type="application/json", HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.teacher.groups.clear()
        self.assertEqual(client.get(self.edit_url(draft)).status_code, 403)

    def test_generating_error_y_publicado_no_son_editables(self):
        published = self.draft(activity=self.activity(), template_version="1.0.2")
        self.review(published)
        published.status = "published"
        published.save()
        for draft in (self.adaptation(), self.adaptation(status="error"), published):
            with self.subTest(status=draft.status):
                self.assertEqual(self.client.get(self.edit_url(draft)).status_code, 409)
                payload = self.payload(draft, content=activity_content())
                self.assertEqual(self.client.post(self.api_url(draft), json.dumps(payload), content_type="application/json").status_code, 409)

    def test_errores_de_apoyos_y_opciones_repetidas_mantienen_el_borrador(self):
        draft = self.draft(activity_type="elegir", content=activity_content("elegir"))
        data = form_data(draft)
        data.update(item_0_options_0="Iguales", item_0_options_1="Iguales", worked_example="", supports=["worked_examples"])
        response = self.client.post(self.edit_url(draft), data)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.context["form"]["item_0_options_0"].value(), "Iguales")
        draft.refresh_from_db()
        self.assertEqual(draft.revision, 1)
