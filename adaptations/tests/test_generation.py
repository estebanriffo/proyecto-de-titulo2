import json
from datetime import timedelta
from unittest.mock import Mock, patch
from uuid import uuid4

import httpx2 as httpx
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase, override_settings, Client
from django.urls import reverse
from django.utils import timezone
from google.genai import types, errors

from adaptations.models import ActivityAdaptation, GeminiRequest
from adaptations.services.gemini import GeminiProvider, SimulatedProvider, ProviderFailure, Proposal
from adaptations.services.generation import prepare_adaptation, generate_adaptation, reserve_request, expire_requests
from adaptations.schemas import SUPPORT_KEYS
from .content_fixtures import activity_content
from .test_sources import SourceFixture
from .test_adaptable_packages import PackageFixture


def configuration(kind="clasificar"):
    return {"reviewed_text": "Material ficticio sobre animales y frutas.", "learning_objective": "Agrupar animales.",
        "educational_level": "Primero básico", "activity_type": kind, "supports": dict.fromkeys(SUPPORT_KEYS, True)}


@override_settings(ADAPTATION_ALLOW_SIMULATED_PROVIDER=True, GEMINI_ENABLED=False)
class GenerationTests(PackageFixture, SourceFixture):
    def setUp(self):
        super().setUp()
        self.prepare_registry()
        self.original = self.source()
        self.client.force_login(self.teacher)

    def job(self, **kwargs):
        data = dict(user=self.teacher, source=self.original, configuration=configuration(), request_key=uuid4(), simulated=True)
        data.update(kwargs)
        return prepare_adaptation(**data)

    def test_cuatro_propuestas_validadas_sin_publicacion_y_previsualizables(self):
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            with self.subTest(kind=kind), override_settings(GEMINI_REQUESTS_PER_MINUTE=10):
                job = self.job(configuration=configuration(kind))
                result, code = generate_adaptation(job.pk, user=self.teacher)
                self.assertEqual(result.status, "succeeded")
                self.assertEqual(code, "")
                draft = ActivityAdaptation.objects.get(pk=job.adaptation_id)
                self.assertEqual(draft.status, "draft")
                self.assertIsNone(draft.activity_id)
                self.assertIsNone(draft.reviewed_revision)
                self.assertEqual(draft.prompt_version, "adaptation-v6")
                url = reverse("adaptations:draft_preview", args=[draft.pk])
                response = self.client.get(url)
                self.assertContains(response, "Pedir una pista")
                self.assertContains(response, "Leer consigna en voz alta")
                self.assertNotIn("allow-same-origin", response.content.decode())
                self.assertNotIn("correct_option_id", response.content.decode())

    def test_reenvios_no_duplican_llamada_ni_borrador(self):
        key = uuid4()
        job = self.job(request_key=key)
        provider = Mock(wraps=SimulatedProvider())
        for _ in range(2):
            same = self.job(request_key=key)
            generate_adaptation(same.pk, user=self.teacher, provider=provider)
        self.assertEqual(provider.generate.call_count, 1)
        self.assertEqual(GeminiRequest.objects.count(), 1)
        self.assertEqual(ActivityAdaptation.objects.count(), 1)
        self.assertEqual(job.pk, same.pk)

    def test_visual_generation_preserves_four_formats_and_prunes_unused_images(self):
        from .test_visual_assets import png
        from adaptations.services.visual_assets import create_asset
        path=self.registry_root/'registry.json';registry=json.loads(path.read_text())
        registry['visual_version']='1.0.0'
        for versions in registry['templates'].values():versions['1.0.0']['visual_protocol']=1
        path.write_text(json.dumps(registry))
        asset=create_asset(user=self.teacher,source=self.original,data=png(),description='Figura educativa ficticia.')
        with override_settings(GEMINI_REQUESTS_PER_MINUTE=10):
            for kind in ('relacionar','clasificar','elegir','ordenar'):
                job=self.job(configuration={**configuration(kind),'visual_mode':'visual','selected_assets':[str(asset.pk)]})
                self.assertEqual(job.adaptation.visual_attachments.count(),1)
                result,code=generate_adaptation(job.pk,user=self.teacher)
                self.assertEqual((result.status,code),('succeeded',''))
                draft=ActivityAdaptation.objects.get(pk=job.adaptation_id)
                self.assertEqual(draft.content['schema_version'],2)
                self.assertEqual(draft.content['items'][0]['visual']['kind'],'sequence')
                self.assertEqual(draft.visual_attachments.count(),0)
                self.assertIsNone(draft.activity_id)

    def test_clave_no_se_reutiliza_para_otro_contenido_docente_o_modalidad(self):
        job = self.job()
        for changes in ({"configuration": configuration("elegir")}, {"user": self.admin}, {"simulated": False}):
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                self.job(request_key=job.request_key, **changes)

    def test_desconfigurado_no_consume_y_conserva_fuente_y_entrada(self):
        job = self.job(simulated=False)
        with patch("adaptations.services.gemini.genai.Client") as client:
            result, code = generate_adaptation(job.pk, user=self.teacher)
        self.assertEqual(code, "configuration_pending")
        self.assertEqual(result.status, "pending")
        self.assertIsNone(result.started_at)
        client.assert_not_called()
        self.assertTrue(self.original.original_file.storage.exists(self.original.original_file.name))

    def test_deshabilitar_proveedor_no_oculta_el_estado_terminal_de_una_solicitud(self):
        job = self.job(simulated=False)
        generate_adaptation(job.pk, user=self.teacher, provider=SimulatedProvider())
        result, code = generate_adaptation(job.pk, user=self.teacher)
        self.assertEqual((result.status, code), ("succeeded", ""))

    def test_vencimiento_se_consulta_aunque_gemini_se_haya_deshabilitado(self):
        job = self.job(simulated=False)
        reserve_request(job.pk)
        GeminiRequest.objects.filter(pk=job.pk).update(lease_expires_at=timezone.now() - timedelta(seconds=1))
        result, code = generate_adaptation(job.pk, user=self.teacher)
        self.assertEqual((result.status, code), ("unknown", "expired"))

    def test_simulador_no_puede_habilitarse_desde_el_cuerpo(self):
        with override_settings(ADAPTATION_ALLOW_SIMULATED_PROVIDER=False), self.assertRaises(PermissionDenied):
            self.job()

    def test_una_llamada_por_docente_y_cuota_por_minuto_con_fecha_de_espera(self):
        first, second = self.job(), self.job()
        first, claimed = reserve_request(first.pk)
        self.assertTrue(claimed)
        second, claimed = reserve_request(second.pk)
        self.assertFalse(claimed)
        self.assertEqual(second.error_code, "busy")
        first.status, first.finished_at = "error", timezone.now()
        first.save()
        with override_settings(GEMINI_REQUESTS_PER_MINUTE=1):
            second, claimed = reserve_request(second.pk)
        self.assertFalse(claimed)
        self.assertEqual(second.error_code, "quota_reached")
        self.assertIsNone(second.started_at)
        self.assertEqual(second.next_eligible_at, first.started_at + timedelta(seconds=60))

    def test_cuota_diaria_y_fallos_iniciados_tambien_cuentan(self):
        first = self.job()
        generate_adaptation(first.pk, user=self.teacher, provider=Mock(generate=Mock(side_effect=ProviderFailure("network_error", unknown=True))))
        second = self.job()
        with override_settings(GEMINI_REQUESTS_PER_DAY=1):
            result, claimed = reserve_request(second.pk)
        self.assertFalse(claimed)
        self.assertEqual(result.error_code, "quota_reached")

    def test_expiracion_y_respuesta_tardia_no_reviven_la_propuesta(self):
        job = self.job()
        def late(config):
            GeminiRequest.objects.filter(pk=job.pk).update(lease_expires_at=timezone.now() - timedelta(seconds=1))
            return SimulatedProvider().generate(config)
        result, code = generate_adaptation(job.pk, user=self.teacher, provider=Mock(generate=late))
        self.assertEqual((result.status, code), ("unknown", "expired"))
        job.adaptation.refresh_from_db()
        self.assertEqual(job.adaptation.status, "error")
        self.assertEqual(job.adaptation.content, {})
        provider = Mock()
        generate_adaptation(job.pk, user=self.teacher, provider=provider)
        provider.generate.assert_not_called()

    def test_permiso_revocado_durante_la_llamada_descarta_la_propuesta(self):
        job = self.job()
        def revoke(config):
            self.teacher.groups.clear()
            return SimulatedProvider().generate(config)
        result, code = generate_adaptation(job.pk, user=self.teacher, provider=Mock(generate=revoke))
        self.assertEqual((result.status, code), ("error", "permission_revoked"))
        job.adaptation.refresh_from_db()
        self.assertEqual(job.adaptation.content, {})

    def test_respuesta_invalida_y_fallo_de_red_no_crean_copia_y_reintento_enlaza(self):
        job = self.job()
        result, code = generate_adaptation(job.pk, user=self.teacher, provider=Mock(generate=Mock(return_value=Proposal({"code": "x"}, "fake"))))
        self.assertEqual(code, "invalid_structure")
        retry = self.job(parent_id=job.adaptation_id)
        result, _ = generate_adaptation(retry.pk, user=self.teacher)
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(result.adaptation.parent_id, job.adaptation_id)
        self.assertEqual(ActivityAdaptation.objects.get(pk=job.adaptation_id).status, "error")

    def test_formulario_csrf_acceso_y_redireccion_al_borrador(self):
        url = reverse("adaptations:source", args=[self.original.pk])
        response = self.client.get(url)
        key = response.context["form"]["request_key"].value()
        data = configuration()
        data.update(supports=list(SUPPORT_KEYS), request_key=key, action="simulate")
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(GeminiRequest.objects.count(), 1)
        preview = response.url
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(preview).status_code, 404)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(preview).status_code, 403)
        self.assertEqual(self.client.post(url, data).status_code, 403)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.teacher)
        self.assertEqual(csrf.post(url, data).status_code, 403)

    def test_pistas_solo_habilitadas_con_indice_valido_y_permiso_vigente(self):
        job = self.job()
        generate_adaptation(job.pk, user=self.teacher)
        url = reverse("adaptations:draft_hint", args=[job.adaptation_id])
        payload = {"item_id": "ejercicio_1", "hint_index": 0}
        response = self.client.post(url, json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {"hint", "has_more"})
        for change in ({"hint_index": True}, {"hint_index": -1}, {"hint_index": 100}, {"item_id": "ajeno"}, {"extra": "x"}):
            self.assertEqual(self.client.post(url, json.dumps({**payload, **change}), content_type="application/json").status_code, 400)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url, json.dumps(payload), content_type="application/json").status_code, 404)

    def test_consulta_recupera_configuracion_y_clave_para_solicitud_pendiente(self):
        job = self.job()
        response = self.client.get(reverse("adaptations:source", args=[self.original.pk]) + f"?request={job.pk}")
        self.assertEqual(str(response.context["form"]["request_key"].value()), str(job.request_key))
        self.assertEqual(response.context["form"]["reviewed_text"].value(), configuration()["reviewed_text"])
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_api_generacion_sesion_csrf_idempotencia_y_estado_sin_contenido_privado(self):
        url = reverse("adaptations:generate")
        payload = {**configuration(), "supports": list(SUPPORT_KEYS), "source_id": str(self.original.pk),
            "request_key": str(uuid4()), "simulated": True}
        response = self.client.post(url, json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "draft")
        self.assertNotIn("content", response.json())
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertEqual(self.client.post(url, json.dumps(payload), content_type="application/json").json()["id"], response.json()["id"])
        state_url = reverse("adaptations:state", args=[response.json()["id"]])
        self.assertEqual(self.client.get(state_url).json()["status"], "draft")
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.teacher)
        self.assertEqual(csrf.post(url, json.dumps(payload), content_type="application/json").status_code, 403)
        csrf.get(reverse("adaptations:source", args=[self.original.pk]))
        token = csrf.cookies["csrftoken"].value
        self.assertEqual(csrf.post(url, json.dumps(payload), content_type="application/json", HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(state_url).status_code, 404)
        self.assertEqual(self.client.post(url, json.dumps(payload), content_type="application/json").status_code, 404)
        self.client.force_login(self.student)
        self.assertEqual(self.client.post(url, json.dumps(payload), content_type="application/json").status_code, 403)
        self.client.logout()
        response = self.client.post(url, json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(response.headers["Content-Type"].startswith("application/json"))

    def test_api_deshabilitada_pendiente_sin_llamada_y_campos_ajenos_rechazados(self):
        payload = {**configuration(), "supports": list(SUPPORT_KEYS), "source_id": str(self.original.pk),
            "request_key": str(uuid4())}
        url = reverse("adaptations:generate")
        with patch("adaptations.services.gemini.genai.Client") as client:
            response = self.client.post(url, json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["error_code"], "configuration_pending")
        client.assert_not_called()
        self.assertEqual(self.client.post(url, json.dumps({**payload, "student_id": self.student.pk}), content_type="application/json").status_code, 400)

    @override_settings(GEMINI_ENABLED=True, GEMINI_BACKEND="developer", GEMINI_MODEL="model-test", GEMINI_API_KEY="fake-test-key")
    def test_api_503_conserva_material_y_reenvios_no_repiten_la_llamada(self):
        payload = {**configuration(), "supports": list(SUPPORT_KEYS), "source_id": str(self.original.pk),
            "request_key": str(uuid4())}
        url = reverse("adaptations:generate")
        with patch("adaptations.services.gemini.genai.Client") as client:
            method = client.return_value.__enter__.return_value.models.generate_content
            method.side_effect = errors.ServerError(503, {"error": {"message": "secret-response"}})
            first = self.client.post(url, json.dumps(payload), content_type="application/json")
            repeated = self.client.post(url, json.dumps(payload), content_type="application/json")
        method.assert_called_once()
        self.assertEqual(first.status_code, 202)
        self.assertEqual(first.json(), repeated.json())
        body = first.json()
        self.assertEqual((body["status"], body["request_status"], body["error_code"]),
            ("error", "error", "provider_temporarily_unavailable"))
        self.assertIn("503", body["message"])
        self.assertIn("Espera unos minutos", body["message"])
        self.assertNotIn("secret-response", first.content.decode())
        self.assertIsNone(body["preview_url"])
        self.assertTrue(body["retry_url"])
        draft = ActivityAdaptation.objects.get()
        self.assertEqual(draft.content, {})
        self.assertIsNone(draft.activity_id)
        self.assertEqual(GeminiRequest.objects.count(), 1)
        self.assertTrue(self.original.original_file.storage.exists(self.original.original_file.name))
        state = self.client.get(reverse("adaptations:state", args=[draft.pk]))
        self.assertEqual(state.json()["error_code"], body["error_code"])

    def test_pistas_y_ejemplo_no_se_habilitan_si_el_docente_no_los_selecciona(self):
        config = configuration()
        config["supports"] = dict.fromkeys(SUPPORT_KEYS, False)
        job = self.job(configuration=config)
        generate_adaptation(job.pk, user=self.teacher)
        response = self.client.get(reverse("adaptations:draft_preview", args=[job.adaptation_id]))
        self.assertNotContains(response, 'id="request-hint"')
        self.assertNotContains(response, 'id="read-instruction"')
        response = self.client.post(reverse("adaptations:draft_hint", args=[job.adaptation_id]),
            json.dumps({"item_id": "ejercicio_1", "hint_index": 0}), content_type="application/json")
        self.assertEqual(response.status_code, 400)


@override_settings(GEMINI_ENABLED=True, GEMINI_BACKEND="developer", GEMINI_MODEL="model-test", GEMINI_API_KEY="fake-test-key", GEMINI_TIMEOUT_SECONDS=45)
class RealAdapterTests(SimpleTestCase):
    @override_settings(GEMINI_THINKING_LEVEL="low")
    def test_nivel_configurado_limita_razonamiento_sin_herramientas_ni_reintentos(self):
        client, method = self.call()
        GeminiProvider().generate(configuration())
        config = method.call_args.kwargs['config']
        self.assertEqual(config.thinking_config.thinking_level, types.ThinkingLevel.LOW)
        self.assertFalse(config.thinking_config.include_thoughts)
        self.assertEqual(config.tools, [])
        self.assertTrue(config.automatic_function_calling.disable)
        self.assertEqual(client.call_args.kwargs['http_options'].retry_options.attempts, 1)
        self.assertEqual(client.call_args.kwargs['http_options'].timeout, 45000)
        method.assert_called_once()

    @override_settings(GEMINI_THINKING_LEVEL="")
    def test_nivel_vacio_conserva_configuracion_del_proveedor(self):
        _, method = self.call()
        GeminiProvider().generate(configuration())
        self.assertIsNone(method.call_args.kwargs['config'].thinking_config)
        method.assert_called_once()

    @override_settings(GEMINI_THINKING_LEVEL="invalid-private-value")
    def test_nivel_invalido_falla_antes_de_crear_cliente_sin_exponer_valor(self):
        client, method = self.call()
        with self.assertRaises(ProviderFailure) as caught:
            GeminiProvider().generate(configuration())
        self.assertEqual(caught.exception.code, 'configuration_pending')
        self.assertNotIn('invalid-private-value', str(caught.exception))
        client.assert_not_called()
        method.assert_not_called()

    def response(self, **changes):
        config = configuration()
        content = activity_content(learning_objective=config["learning_objective"], supports=config["supports"])
        for key in ("schema_version", "activity_type", "learning_objective", "supports"):
            content.pop(key)
        data = {"candidates": [{"finish_reason": "STOP", "content": {"parts": [{"text": json.dumps(content)}]}}],
            "usage_metadata": {"prompt_token_count": 12, "candidates_token_count": 24}}
        data.update(changes)
        return types.GenerateContentResponse.model_validate(data)

    def call(self, response=None, error=None):
        patcher = patch("adaptations.services.gemini.genai.Client")
        client = patcher.start()
        self.addCleanup(patcher.stop)
        method = client.return_value.__enter__.return_value.models.generate_content
        method.return_value = response or self.response()
        method.side_effect = error
        return client, method

    def test_configuracion_prompt_esquema_sin_herramientas_y_sin_reintentos(self):
        client, method = self.call()
        config = {**configuration(), "student_email": "no-enviar@example.invalid", "internal_uuid": str(uuid4())}
        result = GeminiProvider().generate(config)
        self.assertEqual((result.input_tokens, result.output_tokens), (12, 24))
        options = client.call_args.kwargs["http_options"]
        self.assertEqual(options.retry_options.attempts, 1)
        self.assertEqual(options.timeout, 45000)
        call = method.call_args.kwargs
        self.assertNotIn("no-enviar", call["contents"])
        self.assertNotIn("internal_uuid", call["contents"])
        self.assertEqual(call["config"].tools, [])
        self.assertTrue(call["config"].automatic_function_calling.disable)
        self.assertIsNotNone(call["config"].response_json_schema)
        remote_schema=call["config"].response_json_schema["anyOf"][0]
        for name in ("schema_version", "activity_type", "learning_objective", "supports"):
            self.assertNotIn(name, remote_schema["properties"])
            self.assertNotIn(name, remote_schema["required"])
        self.assertEqual(result.content["learning_objective"],config["learning_objective"])
        self.assertEqual(result.content["supports"],config["supports"])
        self.assertIn("DATOS", call["config"].system_instruction)
        method.assert_called_once()

    def test_pdf_inline_uses_reviewed_bytes_without_internal_metadata(self):
        _, method = self.call()
        GeminiProvider().generate({**configuration(), "input_mode": "pdf", "_pdf_bytes": b"%PDF-fictitious",
            "representation_id": str(uuid4()), "representation_sha256": "a" * 64})
        contents = method.call_args.kwargs["contents"]
        self.assertEqual(contents[1].inline_data.mime_type, "application/pdf")
        self.assertEqual(contents[1].inline_data.data, b"%PDF-fictitious")
        self.assertNotIn("representation_id", contents[0].text)
        self.assertNotIn("_pdf_bytes", contents[0].text)

    def test_generated_settings_cannot_override_authoritative_teacher_fields(self):
        response=self.response(candidates=[{"finish_reason":"STOP","content":{"parts":[{"text":json.dumps({"learning_objective":"Cambiar objetivo"})}]}}])
        self.call(response)
        with self.assertRaises(ProviderFailure) as result:
            GeminiProvider().generate(configuration())
        self.assertEqual(result.exception.diagnostics,[{"code":"extra_forbidden","path":"learning_objective"}])

    def test_invalid_solutions_are_not_repaired_by_server_envelope(self):
        content=activity_content("clasificar")
        for key in ("schema_version", "activity_type", "learning_objective", "supports"):content.pop(key)
        content["items"][0]["solution_categories"][0]["category_id"]="inexistente"
        response=self.response(candidates=[{"finish_reason":"STOP","content":{"parts":[{"text":json.dumps(content)}]}}])
        self.call(response)
        with self.assertRaises(ProviderFailure) as result:GeminiProvider().generate(configuration())
        self.assertEqual(result.exception.code,"invalid_structure")

    def test_bloqueo_incompleta_json_invalido_y_sin_contenido(self):
        cases = [
            (self.response(prompt_feedback={"block_reason": "SAFETY"}), "content_blocked"),
            (self.response(candidates=[]), "incomplete_response"),
            (self.response(candidates=[{"finish_reason": "MAX_TOKENS"}]), "incomplete_response"),
            (self.response(candidates=[{"finish_reason": "SAFETY"}]), "content_blocked"),
            (self.response(candidates=[{"finish_reason": "STOP", "content": {"parts": [{"text": "no-json"}]}}]), "invalid_structure"),
            (self.response(candidates=[{"finish_reason": "STOP", "content": {"parts": [{"text": "{}"}]}}]), "insufficient_content"),
        ]
        for response, expected in cases:
            with self.subTest(expected=expected), patch("adaptations.services.gemini.genai.Client") as client:
                client.return_value.__enter__.return_value.models.generate_content.return_value = response
                with self.assertRaises(ProviderFailure) as caught:
                    GeminiProvider().generate(configuration())
                self.assertEqual(caught.exception.code, expected)

    def test_timeout_red_y_error_proveedor_sin_exponer_mensajes_crudos(self):
        for error, code, unknown in ((httpx.ReadTimeout("secret-response"), "timeout", True),
            (httpx.ConnectError("secret-response"), "network_error", True),
            (errors.ClientError(429, {"error": {"message": "secret-response"}}), "provider_quota_reached", False),
            (errors.ServerError(503, {"error": {"message": "secret-response"}}), "provider_temporarily_unavailable", False),
            (errors.ServerError(500, {"error": {"message": "secret-response"}}), "provider_unavailable", False),
            (errors.ServerError(504, {"error": {"message": "secret-response"}}), "timeout", True)):
            with self.subTest(code=code), patch("adaptations.services.gemini.genai.Client") as client:
                method = client.return_value.__enter__.return_value.models.generate_content
                method.side_effect = error
                with self.assertRaises(ProviderFailure) as caught:
                    GeminiProvider().generate(configuration())
                self.assertEqual((caught.exception.code, caught.exception.unknown), (code, unknown))
                self.assertNotIn("secret-response", str(caught.exception))
                self.assertEqual(client.call_args.kwargs["http_options"].retry_options.attempts, 1)
                method.assert_called_once()

    def test_cloud_proyecta_credenciales_de_servidor_y_no_clave_de_desarrollo(self):
        client, _ = self.call()
        with override_settings(GEMINI_BACKEND="cloud", GOOGLE_CLOUD_PROJECT="fake-project", GOOGLE_CLOUD_LOCATION="fake-location"):
            GeminiProvider().generate(configuration())
        self.assertTrue(client.call_args.kwargs["vertexai"])
        self.assertNotIn("api_key", client.call_args.kwargs)

    def test_deshabilitado_no_instancia_cliente(self):
        client, _ = self.call()
        with override_settings(GEMINI_ENABLED=False), self.assertRaises(ProviderFailure):
            GeminiProvider().generate(configuration())
        client.assert_not_called()
