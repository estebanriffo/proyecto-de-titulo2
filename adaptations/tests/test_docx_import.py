import io
import stat
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from django.urls import reverse
from docx import Document

from adaptations.models import AdaptationSource
from adaptations.services.docx import inspect_docx, normalize_docx, normalized_text
from adaptations.services.archives import open_archive, read_entry
from .test_sources import SourceFixture


def document_file(text="La oveja pertenece a los animales.", table=False):
    output = io.BytesIO()
    document = Document()
    document.core_properties.author = "Autor privado que no debe normalizarse"
    document.add_paragraph(text)
    if table:
        cells = document.add_table(rows=1, cols=2).rows[0].cells
        cells[0].text, cells[1].text = "Oveja", "Animales"
        document.add_paragraph("Fin del material.")
    document.save(output)
    return SimpleUploadedFile("actividad.docx", output.getvalue())


def altered_docx(changes=None, extra=None):
    original = document_file()
    output = io.BytesIO()
    with ZipFile(original) as source, ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in source.namelist():
            data = source.read(name)
            if changes and name in changes:
                data = changes[name](data)
            archive.writestr(name, data)
        for name, data in (extra or {}).items():
            archive.writestr(name, data)
    data = output.getvalue()
    for name in extra or {}:
        if "\\" in name:
            data = data.replace(name.replace("\\", "/").encode(), name.encode())
    return SimpleUploadedFile("actividad.docx", data)


class DocxInspectionTests(SimpleTestCase):
    def test_tabla_anidada_conserva_texto_y_orden_dentro_de_la_celda(self):
        document = Document()
        document.add_paragraph("Inicio")
        cell = document.add_table(rows=1, cols=1).cell(0, 0)
        cell.text = "Antes"
        nested = cell.add_table(rows=1, cols=2)
        nested.cell(0, 0).text = "Rojo"
        nested.cell(0, 1).text = "Azul"
        cell.add_paragraph("Después")
        document.add_paragraph("Fin")
        output = io.BytesIO()
        document.save(output)
        content = normalize_docx(SimpleUploadedFile("tablas.docx", output.getvalue()))
        self.assertEqual(normalized_text(content), "Inicio\nAntes\nRojo\tAzul\nDespués\nFin")
        self.assertTrue(content["has_visual_content"])
        self.assertTrue(any("tablas anidadas" in warning for warning in content["warnings"]))

    def test_xml_demasiado_profundo_se_rechaza_sin_error_interno(self):
        def deep(data):
            return data.replace(b"<w:body>", b"<w:body><w:p>" + b"<w:custom>" * 1200
                + b"<w:r><w:t>Texto ficticio</w:t></w:r>" + b"</w:custom>" * 1200 + b"</w:p>")
        with self.assertRaises(ValidationError):
            normalize_docx(altered_docx({"word/document.xml": deep}))

    def test_compresion_no_soportada_se_rechaza_sin_error_interno(self):
        output = io.BytesIO()
        with ZipFile(output, "w") as archive:
            archive.writestr("archivo.xml", b"<x/>")
        data = bytearray(output.getvalue())
        for signature, offset in ((b"PK\x03\x04", 8), (b"PK\x01\x02", 10)):
            index = data.index(signature)
            data[index + offset:index + offset + 2] = (99).to_bytes(2, "little")
        with ZipFile(io.BytesIO(data)) as archive, self.assertRaises(ValidationError):
            read_entry(archive, "archivo.xml", 1024)

    def test_parrafos_tablas_orden_y_sin_metadatos(self):
        content = normalize_docx(document_file(table=True))
        self.assertEqual(content["tables"], [[["Oveja", "Animales"]]])
        self.assertEqual(normalized_text(content), "La oveja pertenece a los animales.\nOveja\tAnimales\nFin del material.")
        self.assertNotIn("Autor privado", str(content))

    def test_rechaza_macros_objetos_y_archivos_activos(self):
        for name in ("word/vbaProject.bin", "word/embeddings/dato.bin", "word/activeX/item.xml", "evil.exe", "word/script.ps1"):
            with self.subTest(name=name), self.assertRaises(ValidationError):
                inspect_docx(altered_docx(extra={name: b"contenido ficticio"}))

    def test_rechaza_rutas_externas_y_duplicados(self):
        for name in ("../fuera.xml", "/externo.xml", "word/../fuera.xml", "word\\archivo.xml", "WORD/document.xml"):
            with self.subTest(name=name), self.assertRaises(ValidationError):
                inspect_docx(altered_docx(extra={name: b"<x/>"}))

    def test_rechaza_dtd_y_entidades_en_cualquier_xml(self):
        xml = b'<!DOCTYPE x [<!ENTITY test SYSTEM "file:///dato-privado">]><x>&test;</x>'
        with self.assertRaises(ValidationError):
            inspect_docx(altered_docx(extra={"customXml/item.xml": xml}))

    def test_rechaza_macros_por_tipo_o_altchunk(self):
        for changes in (
            {"[Content_Types].xml": lambda data: data.replace(b"wordprocessingml.document.main+xml", b"wordprocessingml.macroEnabled.main+xml")},
            {"word/document.xml": lambda data: data.replace(b"<w:body>", b'<w:body><w:altChunk r:id="extra"/>')},
        ):
            with self.assertRaises(ValidationError):
                inspect_docx(altered_docx(changes))

    def test_enlaces_externos_no_se_resuelven_y_texto_borrado_no_se_envia(self):
        def edit(data):
            return data.replace(b"<w:body>", b'<w:body><w:p><w:del w:author="privado"><w:r><w:delText>NO_ENVIAR</w:delText></w:r></w:del></w:p>')
        from unittest.mock import patch
        def external(data):
            return data.replace(b'</Relationships>', b'<Relationship Id="external" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.invalid/no-consultar" TargetMode="External"/></Relationships>')
        with patch("urllib.request.urlopen", side_effect=AssertionError("No se permite consultar recursos externos")):
            content = normalize_docx(altered_docx({"word/document.xml": edit, "word/_rels/document.xml.rels": external}))
        self.assertNotIn("NO_ENVIAR", normalized_text(content))
        self.assertIn("Los enlaces y recursos externos no se consultaron.", content["warnings"])

    def test_rechaza_enlaces_simbolicos_y_cifrado_del_contenedor(self):
        output = io.BytesIO()
        info = ZipInfo("archivo.xml")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        with ZipFile(output, "w") as archive:
            archive.writestr(info, "destino")
        with self.assertRaises(ValidationError):
            open_archive(SimpleUploadedFile("archivo.docx", output.getvalue()), max_upload=1024, max_expanded=1024, max_files=10)
        data = bytearray(document_file().read())
        for signature, offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
            index = data.index(signature)
            data[index + offset] |= 1
        with self.assertRaises(ValidationError):
            inspect_docx(SimpleUploadedFile("archivo.docx", bytes(data)))

    def test_compresion_danada_se_rechaza_sin_error_interno(self):
        output = io.BytesIO()
        with ZipFile(output, "w", ZIP_DEFLATED) as archive:
            archive.writestr("archivo.xml", b"contenido educativo")
        data = bytearray(output.getvalue())
        compressed_start = 30 + len("archivo.xml")
        data[compressed_start] = 6  # Tipo de bloque DEFLATE reservado.
        with ZipFile(io.BytesIO(data)) as archive, self.assertRaises(ValidationError):
            read_entry(archive, "archivo.xml", 1024)

    def test_rechaza_sin_texto_excesivo_y_contaminado(self):
        for upload in (document_file(""), document_file("a" * 30001), SimpleUploadedFile("actividad.docx", b"MZcontenido")):
            with self.assertRaises(ValidationError):
                normalize_docx(upload)

    def test_limites_cantidad_expansion_y_archivo_cifrado(self):
        with self.assertRaises(ValidationError):
            inspect_docx(altered_docx(extra={f"customXml/e{i}.xml": b"<x/>" for i in range(1001)}))
        with self.assertRaises(ValidationError):
            inspect_docx(altered_docx(extra={"word/grande.xml": b"x" * (51 * 1024 * 1024)}))


class SourceUploadTests(SourceFixture):
    def test_carga_privada_y_revision_sin_cliente_de_ia(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("adaptations:new"), {"material": document_file(table=True)})
        self.assertEqual(response.status_code, 302)
        source = AdaptationSource.objects.get()
        self.assertEqual(source.owner_id, self.teacher.pk)
        self.assertEqual(self.client.get(response.url).status_code, 200)
        self.assertTrue(Path(source.original_file.path).is_file())
        response = self.client.post(response.url, {"reviewed_text": "Relacionar oveja con animales.", "learning_objective": "Reconocer categorías.",
            "educational_level": "Básico", "activity_type": "relacionar", "supports": ["brief_instructions"]})
        self.assertContains(response, "Configuración revisada")
        source.refresh_from_db()
        self.assertNotEqual(normalized_text(source.normalized_content), "Relacionar oveja con animales.")

    def test_permisos_fuente_ajena_y_csrf(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("adaptations:new")).status_code, 403)
        source = self.source()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("adaptations:source", args=[source.pk])).status_code, 404)
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.teacher)
        self.assertEqual(client.post(reverse("adaptations:new"), {"material": document_file()}).status_code, 403)

    def test_error_no_deja_original_huerfano_y_html_se_escapa(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("adaptations:new"), {"material": document_file("")})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(AdaptationSource.objects.exists())
        self.assertFalse(any(self.root.rglob("original.docx")))
        response = self.client.post(reverse("adaptations:new"), {"material": document_file("<script>dato ficticio</script>")})
        response = self.client.get(response.url)
        self.assertContains(response, "&lt;script&gt;dato ficticio&lt;/script&gt;")
