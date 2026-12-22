from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.test import SimpleTestCase, override_settings

from adaptations.checks import check_ai_configuration, check_private_storage


@override_settings(
    GEMINI_ENABLED=False, GEMINI_BACKEND="", GEMINI_MODEL="", GEMINI_API_KEY="",
    GOOGLE_CLOUD_PROJECT="", GOOGLE_CLOUD_LOCATION="",
    GEMINI_TIMEOUT_SECONDS=45, LEARNING_ANALYSIS_LEASE_SECONDS=120,
)
class AIConfigurationTests(SimpleTestCase):
    def test_niveles_de_razonamiento_reconocidos_y_opcion_vacia(self):
        for name in ('GEMINI_THINKING_LEVEL', 'GEMINI_ANALYSIS_THINKING_LEVEL'):
            for level in ('', 'minimal', 'low', 'medium', 'high', 'xhigh'):
                with self.subTest(name=name, level=level), override_settings(**{name:level}):
                    self.assertEqual(check_ai_configuration(None), [])

    def test_nivel_invalido_no_muestra_valor_en_error_de_configuracion(self):
        for name in ('GEMINI_THINKING_LEVEL', 'GEMINI_ANALYSIS_THINKING_LEVEL'):
            for level in ('private-value', 3, ['low']):
                with self.subTest(name=name, level=level), override_settings(**{name:level}):
                    errors = check_ai_configuration(None)
                    self.assertEqual([error.id for error in errors], ['adaptations.E009'])
                    self.assertNotIn('private-value', str(errors))

    def test_ia_deshabilitada_no_exige_cuenta_modelo_o_credenciales(self):
        self.assertEqual(check_ai_configuration(None), [])

    @override_settings(GEMINI_ENABLED=True)
    def test_habilitar_ia_exige_modalidad_y_modelo(self):
        codes = {error.id for error in check_ai_configuration(None)}
        self.assertEqual(codes, {"adaptations.E003", "adaptations.E004"})

    @override_settings(
        GEMINI_ENABLED=True, GEMINI_BACKEND="developer", GEMINI_MODEL="modelo-ficticio",
    )
    def test_developer_exige_clave(self):
        errors = check_ai_configuration(None)
        self.assertEqual([error.id for error in errors], ["adaptations.E005"])
        with override_settings(GEMINI_API_KEY="clave-ficticia-no-enviar"):
            self.assertEqual(check_ai_configuration(None), [])

    @override_settings(
        GEMINI_ENABLED=True, GEMINI_BACKEND="cloud", GEMINI_MODEL="modelo-ficticio",
    )
    def test_cloud_exige_proyecto_y_ubicacion(self):
        self.assertEqual(len(check_ai_configuration(None)), 2)
        with override_settings(GOOGLE_CLOUD_PROJECT="proyecto-ficticio", GOOGLE_CLOUD_LOCATION="region-ficticia"):
            self.assertEqual(check_ai_configuration(None), [])

    @override_settings(GEMINI_REQUESTS_PER_DAY=0)
    def test_rechaza_cuota_no_positiva(self):
        self.assertEqual(
            [error.id for error in check_ai_configuration(None)], ["adaptations.E001"],
        )

    @override_settings(LEARNING_ANALYSIS_LEASE_SECONDS=45)
    def test_reserva_del_trabajador_supera_el_plazo_de_la_llamada(self):
        self.assertEqual(
            [error.id for error in check_ai_configuration(None)], ["adaptations.E002"],
        )


class PrivateStorageChecksTests(SimpleTestCase):
    def test_no_permite_originales_dentro_de_medios_o_estaticos_publicos(self):
        roots = (
            settings.MEDIA_ROOT,
            settings.STATIC_ROOT,
            Path(apps.get_app_config("adaptations").path) / "static",
        )
        for root in roots:
            with self.subTest(root=root), override_settings(ADAPTATION_STORAGE_ROOT=Path(root) / "fuentes"):
                self.assertEqual([error.id for error in check_private_storage(None)], ["adaptations.E007"])

    def test_incluye_directorios_estaticos_configurados_con_prefijo(self):
        public = settings.BASE_DIR / "estaticos-de-prueba"
        with override_settings(
            STATICFILES_DIRS=[("recursos", public)], ADAPTATION_STORAGE_ROOT=public / "fuentes",
        ):
            self.assertEqual([error.id for error in check_private_storage(None)], ["adaptations.E007"])
