import hashlib
import io
import tempfile
from pathlib import Path
from zipfile import ZipFile

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.db.models.signals import post_save
from django.test import TestCase, override_settings
from django.urls import reverse
from docx import Document

from accounts.models import User
from activities.models import Activity
from adaptations.models import AdaptationSource


class SourceFixture(TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="aprendo-spec04-sources-")
        self.root = Path(self.directory.name).resolve()
        self.addCleanup(self.directory.cleanup)
        self.storage_settings = override_settings(
            ADAPTATION_STORAGE_ROOT=self.root, SECURE_SSL_REDIRECT=False,
        )
        self.storage_settings.enable()
        self.addCleanup(self.storage_settings.disable)
        self.teacher = self.user("docente", "docente")
        self.other = self.user("otro-docente", "docente")
        self.student = self.user("estudiante", "estudiante")
        self.admin = self.user("administrador", "administrador")
        buffer = io.BytesIO()
        document = Document()
        document.add_paragraph("Material ficticio para clasificar animales.")
        document.save(buffer)
        self.content = buffer.getvalue()

    def user(self, name, role):
        user = User.objects.create_user(f"{name}.fuentes@aprendo.example")
        user.groups.add(Group.objects.get(name=role))
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        return user

    def source(self, **overrides):
        data = {
            "owner": self.teacher,
            "kind": AdaptationSource.Kind.DOCX,
            "original_file": ContentFile(self.content, name="guía-privada.docx"),
            "normalized_content": {"paragraphs": ["Clasificar animales."], "tables": []},
        }
        data.update(overrides)
        return AdaptationSource.objects.create(**data)


class SourceModelTests(SourceFixture):
    def test_guarda_original_con_nombre_interno_y_resumen_calculado(self):
        source = self.source(sha256="0" * 64)
        self.assertEqual(source.sha256, hashlib.sha256(self.content).hexdigest())
        self.assertEqual(source.original_file.name, f"sources/{source.pk}/original.docx")
        self.assertTrue(Path(source.original_file.path).is_relative_to(self.root))
        self.assertEqual(Path(source.original_file.path).read_bytes(), self.content)
        with self.assertRaises(ValueError):
            source.original_file.url

    def test_ignora_las_rutas_del_nombre_aportado(self):
        source = self.source(original_file=ContentFile(self.content, name="../afuera/original.docx"))
        self.assertTrue(Path(source.original_file.path).is_relative_to(self.root))
        self.assertNotIn("afuera", source.original_file.name)

    def test_la_fuente_no_se_modifica_con_un_guardado_posterior(self):
        source = self.source()
        source.normalized_content = {"paragraphs": ["Cambio no permitido."]}
        with self.assertRaises(ValidationError):
            source.save()
        source.refresh_from_db()
        self.assertEqual(source.normalized_content["paragraphs"], ["Clasificar animales."])
        self.assertEqual(Path(source.original_file.path).read_bytes(), self.content)

    def test_borrado_desde_el_campo_no_elimina_el_original_antes_del_rechazo(self):
        source = self.source()
        path = Path(source.original_file.path)
        for save in (True, False):
            with self.subTest(save=save), self.assertRaises(ValidationError):
                source.original_file.delete(save=save)
            self.assertTrue(path.exists())
        source.refresh_from_db()
        self.assertEqual(path.read_bytes(), self.content)

    def test_guardado_directo_del_campo_no_reemplaza_el_original(self):
        source = self.source()
        original_name = source.original_file.name
        with self.assertRaises(ValidationError):
            source.original_file.save("reemplazo.docx", ContentFile(b"Cambio no permitido."))
        source.refresh_from_db()
        self.assertEqual(source.original_file.name, original_name)
        self.assertEqual(Path(source.original_file.path).read_bytes(), self.content)

    def test_el_archivo_guardado_no_se_abre_para_escritura(self):
        source = AdaptationSource.objects.get(pk=self.source().pk)
        for mode in ("wb", "r+b", "a"):
            with self.subTest(mode=mode), self.assertRaises(ValidationError):
                source.original_file.open(mode)
        self.assertEqual(Path(source.original_file.path).read_bytes(), self.content)

    def test_rechaza_transaccion_externa_antes_de_crear_fila_o_archivo(self):
        with self.assertRaises(RuntimeError), transaction.atomic():
            self.source()
        self.assertFalse(AdaptationSource.objects.exists())
        self.assertFalse(any(self.root.rglob("*")))

    def test_no_reutiliza_un_nombre_almacenado_como_si_fuera_un_archivo_nuevo(self):
        source = self.source()
        with self.assertRaises(ValidationError):
            self.source(original_file=source.original_file.name)
        self.assertEqual(AdaptationSource.objects.count(), 1)

    def test_postgresql_rechaza_tipo_invalido_incluso_sin_validacion_del_modelo(self):
        source = self.source()
        with self.assertRaises(IntegrityError), transaction.atomic():
            AdaptationSource.objects.bulk_create([AdaptationSource(
                owner=self.teacher, kind="ejecutable",
                original_file=source.original_file.name, sha256=source.sha256,
            )])
        self.assertEqual(AdaptationSource.objects.count(), 1)

    def test_propietario_inexistente_produce_error_de_validacion(self):
        activity = Activity.objects.create(
            owner=self.teacher, title="Origen ficticio", description="Prueba", entrypoint="index.html",
        )
        with self.assertRaises(ValidationError):
            self.source(owner_id=999999, source_activity=activity)
        self.assertFalse(any(self.root.rglob("*")))

    def test_rechaza_archivo_vacio_o_demasiado_grande(self):
        for size in (0, 10 * 1024 * 1024 + 1):
            upload = ContentFile(b"x", name="prueba.docx")
            upload.size = size
            with self.subTest(size=size), self.assertRaises(ValidationError):
                self.source(original_file=upload)
        self.assertFalse(any(self.root.rglob("*")))

    def test_rechaza_contenido_normalizado_que_no_sea_objeto_acotado(self):
        for content in ([], {"text": "x" * (256 * 1024)}, {"value": float("nan")}):
            with self.subTest(type=type(content)), self.assertRaises(ValidationError):
                self.source(normalized_content=content)

    def test_actividad_de_origen_debe_ser_visible_para_el_propietario(self):
        activity = Activity.objects.create(
            owner=self.other, title="Fuente ficticia", description="Prueba", entrypoint="index.html",
        )
        with self.assertRaises(ValidationError):
            self.source(source_activity=activity)
        source = self.source(owner=self.admin, source_activity=activity)
        self.assertEqual(source.source_activity_id, activity.pk)
        with self.assertRaises(ProtectedError):
            activity.delete()

    def test_el_propietario_se_conserva_mientras_exista_la_fuente(self):
        self.source()
        with self.assertRaises(ProtectedError):
            self.teacher.delete()

    def test_error_despues_de_insertar_revierte_fila_y_elimina_archivo(self):
        def fail_after_insert(sender, instance, **kwargs):
            raise RuntimeError("Fallo ficticio posterior al INSERT.")

        post_save.connect(fail_after_insert, sender=AdaptationSource, weak=False)
        try:
            with self.assertRaises(RuntimeError):
                self.source()
        finally:
            post_save.disconnect(fail_after_insert, sender=AdaptationSource)
        self.assertFalse(AdaptationSource.objects.exists())
        self.assertFalse(any(path.is_file() for path in self.root.rglob("*")))

    def test_escritura_interrumpida_no_deja_un_original_parcial(self):
        class InterruptedUpload(ContentFile):
            def chunks(self, chunk_size=None):
                self.seek(0)
                yield self.read(16)
                raise OSError("Escritura interrumpida de prueba.")

        with self.assertRaises(OSError):
            self.source(original_file=InterruptedUpload(self.content, name="prueba.docx"))
        self.assertFalse(AdaptationSource.objects.exists())
        self.assertFalse(any(path.is_file() for path in self.root.rglob("*")))

    def test_almacenamiento_respeta_un_cambio_de_raiz_entre_entornos(self):
        first = self.source()
        first_path = Path(first.original_file.path)
        second_root = self.root / "otro-entorno"
        with override_settings(ADAPTATION_STORAGE_ROOT=second_root):
            second = self.source()
            self.assertTrue(Path(second.original_file.path).is_relative_to(second_root))
        self.assertTrue(first_path.is_file())


class SourceDownloadTests(SourceFixture):
    def setUp(self):
        super().setUp()
        self.original = self.source()
        self.url = reverse("adaptations:source_original", args=[self.original.pk])

    def test_propietario_y_administrador_descargan_sin_url_publica(self):
        for user in (self.teacher, self.admin):
            self.client.force_login(user)
            with self.subTest(user=user.pk):
                response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(b"".join(response.streaming_content), self.content)
                self.assertIn("attachment", response.headers["Content-Disposition"])
                self.assertIn("material-original.docx", response.headers["Content-Disposition"])
                self.assertIn("no-store", response.headers["Cache-Control"])
                self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.client.get("/media/" + self.original.original_file.name).status_code, 404)

    def test_docente_ajeno_no_conoce_la_existencia_de_la_fuente(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_original_zip_conserva_extension_y_tipo_de_descarga(self):
        buffer = io.BytesIO()
        with ZipFile(buffer, "w") as archive:
            archive.writestr("contenido-de-prueba.txt", "Material ficticio.")
        source = self.source(
            kind=AdaptationSource.Kind.GODOT_ZIP,
            original_file=ContentFile(buffer.getvalue(), name="fuente.zip"),
        )
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("adaptations:source_original", args=[source.pk]))
        self.assertEqual(b"".join(response.streaming_content), buffer.getvalue())
        self.assertTrue(source.original_file.name.endswith("/original.zip"))
        self.assertEqual(response.headers["Content-Type"], "application/zip")
        self.assertIn("material-original.zip", response.headers["Content-Disposition"])

    def test_estudiante_no_descarga_originales(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_visitante_pasa_por_inicio_de_sesion(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("account_login")))

    def test_retirar_rol_revoca_descarga_en_la_siguiente_solicitud(self):
        self.client.force_login(self.teacher)
        self.teacher.groups.clear()
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_sin_correo_verificado_no_se_entrega_el_archivo(self):
        self.client.force_login(self.teacher)
        EmailAddress.objects.filter(user=self.teacher).update(verified=False)
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, "account/verified_email_required.html")
        self.assertNotIn("Content-Disposition", response.headers)

    def test_un_archivo_ausente_da_404_sin_exponer_su_ruta(self):
        self.original.original_file.storage.delete(self.original.original_file.name)
        self.client.force_login(self.teacher)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(response, str(self.root), status_code=404)
