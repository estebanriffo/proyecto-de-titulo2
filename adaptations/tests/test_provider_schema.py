from copy import deepcopy

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from adaptations.schemas import activity_json_schema, validate_activity_content
from adaptations.services.gemini import provider_json_schema
from learning.schemas import analysis_json_schema
from .content_fixtures import activity_content


class ProviderSchemaTests(SimpleTestCase):
    def test_proyecta_sin_mutar_contrato_ni_quitar_campos_obligatorios(self):
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            with self.subTest(kind=kind):
                original = activity_json_schema(kind)
                saved = deepcopy(original)
                projected = provider_json_schema(original)
                self.assertEqual(original, saved)
                self.assertEqual(projected["required"], original["required"])
                self.assertEqual(set(projected["properties"]), set(original["properties"]))
                self.assertEqual(projected["properties"]["activity_type"]["const"], kind)
                self.assertEqual(projected["properties"]["schema_version"]["const"], 1)
                self.assertEqual(projected["additionalProperties"], False)
                self.assertNotIn("maxItems", projected["properties"]["items"])
                self.assertIn("maxItems", original["properties"]["items"])

    def test_el_validador_local_conserva_limites_y_soluciones_completas(self):
        for change in ({"title": "x" * 101}, {"items": []}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                validate_activity_content(activity_content(**change))
        content = activity_content()
        content["items"][0]["solution_categories"] = []
        with self.assertRaises(ValidationError):
            validate_activity_content(content)

    def test_aplica_la_misma_proyeccion_a_informes(self):
        schema = analysis_json_schema()
        projected = provider_json_schema(schema)
        self.assertEqual(projected["required"], schema["required"])
        self.assertNotIn("maxItems", projected["properties"]["observations"])
        self.assertIn("maxItems", schema["properties"]["observations"])
