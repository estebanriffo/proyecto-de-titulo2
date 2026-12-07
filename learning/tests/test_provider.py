import json
from unittest.mock import patch
from django.test import SimpleTestCase, override_settings
from google.genai import types
from adaptations.services.gemini import ProviderFailure
from learning.provider import GeminiLearningProvider, SimulatedLearningProvider


@override_settings(GEMINI_ENABLED=True, GEMINI_BACKEND="developer", GEMINI_MODEL="fake-model", GEMINI_API_KEY="fake-test-key")
class LearningProviderTests(SimpleTestCase):
    def projection(self):
        return {"evidence_refs": ["r1"], "runs_count": 1, "activities_count": 1, "runs": [], "limitations": {"single_run": True}}

    def test_sdk_envia_solo_resumen_estructurado_prompt_versionado_y_ninguna_herramienta(self):
        projection = self.projection()
        content = SimulatedLearningProvider().generate(projection).content
        response = types.GenerateContentResponse.model_validate({"candidates": [{"finish_reason": "STOP", "content": {"parts": [{"text": json.dumps(content)}]}}],
            "usage_metadata": {"prompt_token_count": 25, "candidates_token_count": 40}})
        with patch("adaptations.services.gemini.genai.Client") as client:
            method = client.return_value.__enter__.return_value.models.generate_content
            method.return_value = response
            result = GeminiLearningProvider().generate(projection)
        self.assertEqual((result.input_tokens, result.output_tokens), (25, 40))
        call = method.call_args.kwargs
        self.assertEqual(json.loads(call["contents"]), projection)
        self.assertEqual(call["config"].tools, [])
        self.assertIn("No diagnostiques", call["config"].system_instruction)
        self.assertTrue(call["config"].automatic_function_calling.disable)
        self.assertEqual(client.call_args.kwargs["http_options"].retry_options.attempts, 1)
        self.assertIsNotNone(call["config"].response_json_schema)
        method.assert_called_once()

    def test_bloqueo_respuesta_incompleta_y_json_invalido_no_producen_informe(self):
        cases = [({"prompt_feedback": {"block_reason": "SAFETY"}}, "content_blocked"),
            ({"candidates": [{"finish_reason": "MAX_TOKENS"}]}, "incomplete_response"),
            ({"candidates": [{"finish_reason": "STOP", "content": {"parts": [{"text": "{}"}]}}]}, "invalid_structure")]
        for data, expected in cases:
            with self.subTest(expected=expected), patch("adaptations.services.gemini.genai.Client") as client:
                client.return_value.__enter__.return_value.models.generate_content.return_value = types.GenerateContentResponse.model_validate(data)
                with self.assertRaises(ProviderFailure) as caught: GeminiLearningProvider().generate(self.projection())
                self.assertEqual(caught.exception.code, expected)
