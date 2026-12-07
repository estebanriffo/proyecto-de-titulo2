import io
import tempfile
from pathlib import Path

from django.core.files.base import ContentFile
from django.db import connection
from django.test import TransactionTestCase, override_settings
from docx import Document

from accounts.models import User
from adaptations.models import AdaptationSource


class SourceTransactionFixture(TransactionTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="aprendo-source-transactions-")
        self.root = Path(self.directory.name).resolve()
        self.addCleanup(self.directory.cleanup)
        config = override_settings(ADAPTATION_STORAGE_ROOT=self.root)
        config.enable()
        self.addCleanup(config.disable)
        self.owner = User.objects.create_user("transaccion.ficticia@aprendo.example")
        buffer = io.BytesIO()
        document = Document()
        document.add_paragraph("Documento ficticio para la revisión transaccional.")
        document.save(buffer)
        self.content = buffer.getvalue()

    def source(self):
        return AdaptationSource.objects.create(
            owner=self.owner, kind=AdaptationSource.Kind.DOCX,
            original_file=ContentFile(self.content, name="prueba.docx"),
        )


class SourceTransactionTests(SourceTransactionFixture):
    def test_la_creacion_esta_confirmada_al_retornar_del_guardado(self):
        self.assertTrue(connection.get_autocommit())
        source = self.source()
        source_id = source.pk
        path = Path(source.original_file.path)
        connection.close()
        restored = AdaptationSource.objects.get(pk=source_id)
        self.assertEqual(restored.sha256, source.sha256)
        self.assertEqual(path.read_bytes(), self.content)

    def test_transaccion_manual_se_rechaza_sin_crear_originales_huerfanos(self):
        connection.set_autocommit(False)
        try:
            with self.assertRaises(RuntimeError):
                self.source()
        finally:
            connection.rollback()
            connection.set_autocommit(True)
        self.assertFalse(AdaptationSource.objects.exists())
        self.assertFalse(any(self.root.rglob("*")))
