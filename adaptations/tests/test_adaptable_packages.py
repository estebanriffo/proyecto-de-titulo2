import hashlib
import io
import json
import logging
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from accounts.logging import InvitationTokenFilter
from adaptations.services.godot import import_adaptable_zip, trusted_file
from adaptations.services.evaluation import evaluate_answer, public_content
from learning.models import StudentActivityRun, StudentInteractionEvent
from .content_fixtures import activity_content
from .test_sources import SourceFixture


class PackageFixture:
    def prepare_registry(self):
        self.directory = tempfile.TemporaryDirectory(prefix="aprendo-registry-")
        self.addCleanup(self.directory.cleanup)
        self.registry_root = Path(self.directory.name)
        self.files = {"index.html": b"<html>Exportacion ficticia de confianza</html>", "index.js": b"// prueba", "index.wasm": b"\x00asm\x01\x00\x00\x00", "index.pck": b"GDPCfixture"}
        artifact = self.registry_root / "test-1"
        artifact.mkdir()
        for name, data in self.files.items():
            (artifact / name).write_bytes(data)
        record = {"directory": "test-1", "entrypoint": "index.html", "files": {name: hashlib.sha256(data).hexdigest() for name, data in self.files.items()}}
        path = self.registry_root / "registry.json"
        path.write_text(json.dumps({"schema_version": 1, "templates": {kind: {"1.0.0": record} for kind in ("relacionar", "clasificar", "elegir", "ordenar")}}))
        self.settings_override = override_settings(GODOT_TEMPLATE_ROOT=self.registry_root, GODOT_TEMPLATE_REGISTRY=path)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)

    def package(self, kind="clasificar", *, changes=None, manifest=None, content=None):
        files = {**self.files, "aprendo/manifest.json": json.dumps(manifest or {"format": "aprendo-adaptable", "schema_version": 1,
            "template_id": kind, "template_version": "1.0.0", "entrypoint": "index.html"}),
            "aprendo/content.json": json.dumps(content or activity_content(kind))}
        files.update(changes or {})
        output = io.BytesIO()
        with ZipFile(output, "w", ZIP_DEFLATED) as archive:
            for name, data in files.items():
                archive.writestr(name, data)
        return SimpleUploadedFile("actividad.zip", output.getvalue())


class AdaptablePackageTests(PackageFixture, SimpleTestCase):
    def setUp(self):
        self.prepare_registry()

    def test_importa_las_cuatro_variantes_sin_ejecutar_binarios(self):
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            self.assertEqual(import_adaptable_zip(self.package(kind))["content"]["activity_type"], kind)

    def test_rechaza_codigo_modificado_archivos_extra_y_json_fuera_de_ruta(self):
        for changes in ({"index.js": b"codigo cambiado"}, {"extra.html": b"x"}, {"datos.json": b"{}"}, {"../escape.js": b"x"}):
            with self.subTest(changes=tuple(changes)), self.assertRaises(ValidationError):
                import_adaptable_zip(self.package(changes=changes))

    def test_manifiesto_version_formato_y_tipo_de_contenido_coherentes(self):
        valid = {"format": "aprendo-adaptable", "schema_version": 1, "template_id": "clasificar", "template_version": "1.0.0", "entrypoint": "index.html"}
        for change in ({"template_version": "inexistente"}, {"schema_version": True}, {"entrypoint": "../fuera.html"}, {"code": "extra"}, {"template_id": "elegir"}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                import_adaptable_zip(self.package(manifest={**valid, **change}))

    def test_archivos_instalados_se_verifican_y_no_admiten_json_privado(self):
        self.assertEqual(trusted_file("clasificar", "1.0.0", "index.js").read_bytes(), self.files["index.js"])
        for path in ("aprendo/content.json", "../../fuera", "desconocido.js"):
            with self.assertRaises(ValidationError):
                trusted_file("clasificar", "1.0.0", path)
        (self.registry_root / "test-1/index.js").write_bytes(b"alterado")
        with self.assertRaises(ValidationError):
            trusted_file("clasificar", "1.0.0", "index.js")

    def test_oculta_token_de_previsualizacion_en_logs(self):
        record = logging.LogRecord("django.server", logging.INFO, __file__, 1, 'GET /activities/adaptations/preview/files/secreto/index.wasm', (), None)
        InvitationTokenFilter().filter(record)
        self.assertNotIn("secreto", record.getMessage())


class EvaluationTests(SimpleTestCase):
    def test_evalua_respuestas_validas_correctas_e_incorrectas_de_los_cuatro_tipos(self):
        for kind, correct, wrong, element in (
            ("relacionar", "animales", "frutas", "oveja"), ("clasificar", "animales", "frutas", "oveja"),
            ("elegir", "animales", "frutas", None), ("ordenar", ["paso_1", "paso_2", "paso_3"], ["paso_3", "paso_2", "paso_1"], None),
        ):
            content = activity_content(kind)
            for selection, expected in ((correct, True), (wrong, False)):
                result = evaluate_answer(content, item_id="ejercicio_1", selection=selection, element_id=element)
                self.assertEqual(result["is_correct"], expected)
                self.assertEqual(set(result), {"unit_key", "is_correct", "feedback"})

    def test_rechaza_referencias_ajenas_tipos_y_permutaciones_invalidas(self):
        for kind, selection, element in (("relacionar", "ajeno", "oveja"), ("clasificar", "animales", "ajeno"),
            ("relacionar", "animales", []), ("clasificar", "animales", {}),
            ("elegir", ["animales"], None), ("ordenar", ["paso_1"] * 3, None), ("ordenar", "paso_1", None)):
            with self.subTest(kind=kind), self.assertRaises(ValidationError):
                evaluate_answer(activity_content(kind), item_id="ejercicio_1", selection=selection, element_id=element)

    def test_proyeccion_no_envia_soluciones_hints_o_feedback_completos(self):
        forbidden = {"solution_pairs", "solution_categories", "correct_option_id", "correct_order", "hints", "feedback_correct", "feedback_incorrect"}
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            content = activity_content(kind)
            result = public_content(content)
            self.assertFalse(forbidden & set(result["items"][0]))
            self.assertNotEqual(content, result)


class PreviewTests(PackageFixture, SourceFixture):
    def setUp(self):
        super().setUp()
        self.prepare_registry()
        self.client.force_login(self.teacher)

    def test_html_y_json_evalua_sin_guardar_progreso_y_sin_soluciones_en_packet(self):
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            response = self.client.get(reverse("adaptations:example_preview", args=[kind]))
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("solution_pairs", response.content.decode())
            self.assertNotIn("correct_option_id", response.content.decode())
            self.assertNotIn("allow-same-origin", response.content.decode())
            self.assertContains(response, '/static/adaptations/protocol.js')
        response = self.client.post(reverse("adaptations:example_answer", args=["clasificar"]),
            json.dumps({"item_id": "ejercicio_1", "element_id": "oveja", "selection": "animales"}), content_type="application/json")
        self.assertTrue(response.json()["is_correct"])
        self.assertFalse(StudentActivityRun.objects.exists())
        self.assertFalse(StudentInteractionEvent.objects.exists())

    def test_se_rechazan_resultado_del_cliente_y_acceso_estudiantil(self):
        url = reverse("adaptations:example_answer", args=["elegir"])
        self.assertEqual(self.client.post(url, json.dumps({"item_id": "ejercicio_1", "selection": "animales", "is_correct": True}), content_type="application/json").status_code, 400)
        malformed = reverse("adaptations:example_answer", args=["clasificar"])
        self.assertEqual(self.client.post(malformed, json.dumps({"item_id": "ejercicio_1", "element_id": [], "selection": "animales"}), content_type="application/json").status_code, 400)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("adaptations:example_preview", args=["elegir"])).status_code, 403)
        self.assertEqual(self.client.post(url, json.dumps({"item_id": "ejercicio_1", "selection": "animales"}), content_type="application/json").status_code, 403)

    def test_carga_zip_y_source_preview_exige_propietario(self):
        response = self.client.post(reverse("adaptations:new"), {"material": self.package()})
        self.assertEqual(response.status_code, 302)
        from adaptations.models import AdaptationSource
        source = AdaptationSource.objects.get()
        review = self.client.get(reverse("adaptations:source", args=[source.pk]))
        self.assertEqual(review.context["form"]["activity_type"].value(), "clasificar")
        url = reverse("adaptations:source_preview", args=[source.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_assets_autorizados_no_exponen_json_y_revocan_sesion_y_csrf(self):
        response = self.client.get(reverse("adaptations:example_preview", args=["clasificar"]))
        url = response.context["game_url"]
        asset = self.client.get(url)
        self.assertEqual(asset.status_code, 200)
        self.assertIn("sandbox allow-scripts", asset.headers["Content-Security-Policy"])
        self.assertContains(asset, "__aamr_audio_bridge.js")
        bridge_url = url.rsplit("/", 1)[0] + "/__aamr_audio_bridge.js"
        bridge = self.client.get(bridge_url)
        self.assertEqual(bridge.status_code, 200)
        self.assertIn(b"aamr:set-volume", b"".join(bridge.streaming_content))
        self.assertEqual(self.client.get(url.rsplit("/", 1)[0] + "/aprendo/content.json").status_code, 404)
        self.teacher.groups.clear()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(bridge_url).status_code, 404)
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post(reverse("adaptations:example_answer", args=["elegir"]), '{}', content_type="application/json").status_code, 403)
