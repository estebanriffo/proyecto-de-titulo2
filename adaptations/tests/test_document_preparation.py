import hashlib
import io
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import ValidationError, PermissionDenied
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from pypdf import PdfWriter

from adaptations.models import AdaptationSourceRepresentation as Representation
from adaptations.services.document_preparation import request_preparation, process_preparation, preparation_snapshot, pdf_for_generation
from adaptations.services.pdf_conversion import validate_pdf, converter_version, PreparationFailure
from adaptations.services.generation import prepare_adaptation, generate_adaptation
from adaptations.services.gemini import SimulatedProvider
from .test_sources import SourceFixture
from .test_adaptable_packages import PackageFixture
from .test_generation import configuration


def pdf_bytes(pages=1):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=100, height=100)
    stream = io.BytesIO()
    writer.write(stream)
    return stream.getvalue()


class PdfValidationTests(SimpleTestCase):
    @override_settings(DOCUMENT_CONVERTER_IMAGE="sha256:" + "a" * 64)
    @patch("adaptations.services.pdf_conversion.shutil.which", return_value="docker")
    def test_conversion_has_network_and_resource_isolation(self, which):
        from pathlib import Path
        import tempfile
        from types import SimpleNamespace
        from django.core.files.base import ContentFile
        from adaptations.services.pdf_conversion import convert_docx
        content = b"fictitious-docx"
        source = SimpleNamespace(original_file=ContentFile(content), sha256=hashlib.sha256(content).hexdigest())
        calls = []
        def run(args, **kwargs):
            calls.append((args,kwargs))
            if args[1] == "exec" and args[3] == "head": kwargs["stdout"].write(pdf_bytes())
            return SimpleNamespace(returncode=0)
        with patch("adaptations.services.pdf_conversion.subprocess.run", side_effect=run):
            data,pages=convert_docx(source)
        create=calls[0][0]
        for flag in ("--network=none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges","--memory=512m","--cpus=1","--pids-limit=64","--user=65534:65534","--pull=never"):
            self.assertIn(flag,create)
        self.assertEqual(calls[-1][0][1:3],["rm","--force"])
        self.assertIn(["start"], [args[1:2] for args,_ in calls])
        self.assertTrue(any(args[1:2] == ["exec"] for args,_ in calls))
        self.assertEqual(pages,1)
        self.assertEqual(validate_pdf(data),1)
        self.assertTrue(all(kwargs["timeout"] <= 60 for _,kwargs in calls))

    def test_exporter_actions_are_removed_without_relaxing_validation(self):
        from adaptations.services.pdf_conversion import passive_pdf
        from pypdf.generic import NameObject, DictionaryObject, TextStringObject
        writer=PdfWriter();writer.add_blank_page(width=100,height=100)
        writer._root_object[NameObject('/OpenAction')]=DictionaryObject({NameObject('/S'):NameObject('/JavaScript'),NameObject('/JS'):TextStringObject('fictitious()')})
        buffer=io.BytesIO();writer.write(buffer)
        with self.assertRaises(PreparationFailure):validate_pdf(buffer.getvalue())
        result=passive_pdf(buffer.getvalue())
        self.assertEqual(validate_pdf(result),1)
        self.assertNotIn(b'fictitious()',result)

    def test_diagnostic_does_not_retain_unknown_field_names_or_values(self):
        from adaptations.services.gemini import validate_proposal, ProviderFailure
        from adaptations.schemas import validate_diagnostics
        from .content_fixtures import activity_content
        content = activity_content("clasificar")
        content["private-student-name"] = "sensitive value"
        with self.assertRaises(ProviderFailure) as error:
            validate_proposal(content,configuration())
        diagnostics = error.exception.diagnostics
        validate_diagnostics(diagnostics)
        self.assertNotIn("private-student-name",str(diagnostics))
        self.assertNotIn("sensitive value",str(diagnostics))
        self.assertTrue(diagnostics)

    def test_pdf_limits_and_corruption(self):
        self.assertEqual(validate_pdf(pdf_bytes()), 1)
        for data in (b"", b"not-pdf", pdf_bytes(21), b"%PDF-" + b"x" * (10 * 1024 * 1024)):
            with self.subTest(size=len(data)), self.assertRaises(PreparationFailure):
                validate_pdf(data)

    @override_settings(DOCUMENT_CONVERTER_IMAGE="")
    def test_missing_isolated_converter_is_explicit(self):
        with self.assertRaises(PreparationFailure) as error:
            converter_version()
        self.assertEqual(error.exception.code, "converter_unavailable")


@override_settings(ADAPTATION_ALLOW_SIMULATED_PROVIDER=True, GEMINI_ENABLED=False)
class PreparationTests(PackageFixture, SourceFixture):
    def setUp(self):
        super().setUp()
        self.prepare_registry()
        self.original = self.source()

    def representation(self):
        return Representation.objects.create(source=self.original, source_sha256=self.original.sha256, converter_version="test-converter")

    def process(self, item):
        with patch("adaptations.services.document_preparation.converter_version", return_value="test-converter"), patch(
            "adaptations.services.document_preparation.convert_docx", return_value=(pdf_bytes(), 1)):
            self.assertTrue(process_preparation(item.pk))
        item.refresh_from_db()
        return item

    def test_preparation_is_private_immutable_and_hashed(self):
        item = self.process(self.representation())
        self.assertEqual(item.status, "ready")
        self.assertEqual(item.sha256, hashlib.sha256(pdf_bytes()).hexdigest())
        with self.assertRaises(ValueError): item.file.url
        with self.assertRaises(ValidationError): item.file.delete()
        with self.assertRaises(ValidationError): item.save()
        self.client.force_login(self.teacher)
        url = reverse("adaptations:source_pdf", args=[self.original.pk,item.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code,200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(b"".join(response.streaming_content), pdf_bytes())
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code,404)

    def test_text_does_not_require_pdf_but_visual_text_requires_confirmation(self):
        self.assertEqual(preparation_snapshot(user=self.teacher,source=self.original,configuration=configuration())["input_mode"],"text")
        self.original.normalized_content["has_visual_content"] = True
        with self.assertRaises(ValidationError):
            preparation_snapshot(user=self.teacher,source=self.original,configuration=configuration())
        data = {**configuration(), "representation_reviewed": True}
        self.assertEqual(preparation_snapshot(user=self.teacher,source=self.original,configuration=data)["input_mode"],"text")

    def test_pdf_cannot_be_generated_before_review_or_from_other_source(self):
        item = self.process(self.representation())
        data = {**configuration(), "input_mode":"pdf", "representation_id":item.pk}
        with self.assertRaises(ValidationError):
            prepare_adaptation(user=self.teacher,source=self.original,configuration=data,request_key=uuid4(),simulated=True)
        data["representation_reviewed"] = True
        job = prepare_adaptation(user=self.teacher,source=self.original,configuration=data,request_key=uuid4(),simulated=True)
        self.assertEqual(job.adaptation.input_snapshot["representation_sha256"],item.sha256)
        self.assertNotIn("_pdf_bytes",job.adaptation.input_snapshot)
        result, _ = generate_adaptation(job.pk,user=self.teacher,provider=SimulatedProvider())
        self.assertEqual(result.status,"succeeded")
        with self.assertRaises(ValidationError):
            prepare_adaptation(user=self.teacher,source=self.source(),configuration=data,request_key=uuid4(),simulated=True)

    def test_failure_or_revocation_never_publishes_pdf(self):
        item = self.representation()
        with patch("adaptations.services.document_preparation.converter_version",return_value="test-converter"), patch(
            "adaptations.services.document_preparation.convert_docx",side_effect=PreparationFailure("conversion_timeout")):
            self.assertFalse(process_preparation(item.pk))
        item.refresh_from_db()
        self.assertEqual((item.status,item.error_code),("error","conversion_timeout"))
        self.assertFalse(item.file)

    def test_revocation_during_conversion_discards_result(self):
        item = self.representation()
        def revoked(source):
            self.teacher.groups.clear()
            return pdf_bytes(), 1
        with patch("adaptations.services.document_preparation.converter_version",return_value="test-converter"), patch(
            "adaptations.services.document_preparation.convert_docx",side_effect=revoked):
            self.assertFalse(process_preparation(item.pk))
        item.refresh_from_db()
        self.assertEqual(item.error_code,"permission_revoked")
        self.assertFalse(item.file)

    def test_expired_reservation_cannot_publish_late_pdf(self):
        item = self.representation()
        def expired(source):
            Representation.objects.filter(pk=item.pk).update(lease_expires_at=timezone.now()-timedelta(seconds=1))
            return pdf_bytes(), 1
        with patch("adaptations.services.document_preparation.converter_version",return_value="test-converter"), patch(
            "adaptations.services.document_preparation.convert_docx",side_effect=expired):
            self.assertFalse(process_preparation(item.pk))
        item.refresh_from_db()
        self.assertFalse(item.file)

    def test_pdf_file_write_is_cleaned_if_database_update_fails(self):
        item = self.representation()
        from django.db.models.query import QuerySet
        original_update = QuerySet.update
        def fail_ready(queryset, **kwargs):
            if kwargs.get("status")=="ready": raise RuntimeError("fictitious database failure")
            return original_update(queryset,**kwargs)
        with patch("adaptations.services.document_preparation.converter_version",return_value="test-converter"), patch(
            "adaptations.services.document_preparation.convert_docx",return_value=(pdf_bytes(),1)), patch.object(QuerySet,"update",fail_ready):
            self.assertFalse(process_preparation(item.pk))
        self.assertEqual(list(self.root.rglob("material.pdf")),[])

    def test_pdf_hash_change_is_rejected_before_provider_call(self):
        item = self.process(self.representation())
        snapshot={"representation_id":str(item.pk),"representation_sha256":item.sha256}
        from pathlib import Path
        Path(item.file.path).write_bytes(b"tampered")
        with self.assertRaises(PreparationFailure): pdf_for_generation(self.original,snapshot)

    def test_task_claim_is_not_repeated_and_unauthorized_request_fails(self):
        item = self.process(self.representation())
        with patch("adaptations.services.document_preparation.convert_docx") as convert:
            self.assertFalse(process_preparation(item.pk))
        convert.assert_not_called()
        with self.assertRaises(PermissionDenied): request_preparation(user=self.other,source=self.original)

    def test_delete_source_removes_only_its_pdf_after_commit(self):
        item = self.process(self.representation())
        storage, name = item.file.storage, item.file.name
        with self.captureOnCommitCallbacks(execute=True): self.original.delete()
        self.assertFalse(storage.exists(name))

    def test_unknown_pdf_conversion_configuration_is_reported_without_generation(self):
        self.client.force_login(self.teacher)
        with override_settings(DOCUMENT_CONVERTER_IMAGE=""):
            response=self.client.post(reverse("adaptations:source",args=[self.original.pk]), {"action":"prepare_pdf"})
        self.assertContains(response,"No está disponible el conversor aislado")
        self.assertEqual(Representation.objects.count(),0)
