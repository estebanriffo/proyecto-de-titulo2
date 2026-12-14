import io
from PIL import Image
from django.core.exceptions import ValidationError,PermissionDenied
from django.urls import reverse
from django.db import transaction
from unittest.mock import patch
from .test_sources import SourceFixture
from .test_adaptable_packages import PackageFixture
from .content_fixtures import activity_content
from adaptations.models import ActivityAdaptation
from adaptations.services.visual_assets import create_asset,normalized_image,resolve_content_assets,sync_attachments,verify_attachments


def png():
    stream=io.BytesIO();Image.new('RGB',(120,80),'blue').save(stream,format='PNG');return stream.getvalue()


class VisualAssetsTests(PackageFixture,SourceFixture):
    def setUp(self):
        super().setUp();self.prepare_registry();self.original=self.source()

    def asset(self,**changes):
        return create_asset(user=self.teacher,source=self.original,data=png(),description='Figura azul de referencia.',**changes)

    def test_private_immutable_normalized_asset_and_permissions(self):
        asset=self.asset();self.assertEqual((asset.width,asset.height),(120,80))
        with self.assertRaises(ValueError):asset.file.url
        with self.assertRaises(ValidationError):asset.save()
        with self.assertRaises(ValidationError):asset.file.delete()
        url=reverse('adaptations:visual_candidate',args=[asset.pk])
        self.client.force_login(self.teacher);response=self.client.get(url);self.assertEqual(response.status_code,200)
        self.assertTrue(b''.join(response.streaming_content).startswith(b'\x89PNG'))
        self.client.force_login(self.other);self.assertEqual(self.client.get(url).status_code,404)
        with self.assertRaises(PermissionDenied):create_asset(user=self.other,source=self.original,data=png(),description='Figura.')

    def test_invalid_images_crops_and_description_are_rejected(self):
        for data,changes in [(b'<svg></svg>',{}),(png(),{'crop':[-1,0,10,10]}),(png(),{'rotation':13})]:
            with self.assertRaises(ValidationError):normalized_image(data,**changes)
        with self.assertRaises(ValidationError):create_asset(user=self.teacher,source=self.original,data=png(),description='https://example.test/')

    def test_file_is_removed_when_database_persistence_fails(self):
        from adaptations.models import AdaptationVisualAsset
        with patch.object(AdaptationVisualAsset,'save',side_effect=RuntimeError('fictitious')):
            with self.assertRaises(RuntimeError):self.asset()
        self.assertEqual(list(self.root.rglob('image.png')),[])

    def test_manifest_authorization_and_hash(self):
        asset=self.asset();content=activity_content();draft=ActivityAdaptation.objects.create(owner=self.teacher,source=self.original,
            activity_type=content['activity_type'],learning_objective=content['learning_objective'],educational_level='Primero',supports=content['supports'],content=content,status='draft',template_version='1.0.0')
        key='img_'+asset.pk.hex
        content.update(schema_version=2);content['items'][0]['visual']={'kind':'image','resource_key':key,'description':'Figura.'}
        content,assets=resolve_content_assets(draft,content);sync_attachments(draft,assets)
        self.assertEqual(verify_attachments(draft,content=content)[key].asset_id,asset.pk)
        from pathlib import Path
        Path(asset.file.path).write_bytes(b'tampered')
        with self.assertRaises(ValidationError):verify_attachments(draft,content=content)

    def test_wizard_get_is_read_only_and_configuration_is_scoped(self):
        from adaptations.models import ActivityPreparation
        self.client.force_login(self.teacher);url=reverse('adaptations:prepare',args=[self.original.pk])
        self.assertContains(self.client.get(url),'Guardar selección y continuar')
        self.assertEqual(ActivityPreparation.objects.count(),0)
        response=self.client.post(url,{'action':'material','workspace_revision':0})
        self.assertEqual(response.status_code,302);workspace=ActivityPreparation.objects.get()
        self.assertEqual(workspace.owner,self.teacher)
        self.assertEqual(self.client.post(url,{'action':'material','workspace_revision':0}).status_code,400)
        self.client.force_login(self.other);self.assertEqual(self.client.get(url).status_code,404)

    def test_word_extraction_is_bounded_idempotent_and_preserves_original(self):
        from docx import Document
        from django.core.files.base import ContentFile
        from adaptations.services.visual_assets import word_images
        document=Document();document.add_paragraph('Material ficticio.');document.add_picture(io.BytesIO(png()))
        buffer=io.BytesIO();document.save(buffer)
        source=self.source(original_file=ContentFile(buffer.getvalue(),name='imagen.docx'))
        self.assertEqual(len(list(word_images(source))),1)
        self.client.force_login(self.teacher);url=reverse('adaptations:prepare',args=[source.pk])
        self.assertContains(self.client.post(url,{'action':'extract'}),'Imágenes preparadas: 1')
        self.assertContains(self.client.post(url,{'action':'extract'}),'Imágenes preparadas: 0')
        self.assertEqual(source.visual_candidates.count(),1)
        with source.original_file.open('rb') as original:self.assertEqual(original.read(),buffer.getvalue())

    def test_generation_does_not_replace_concurrently_saved_preparation(self):
        from types import SimpleNamespace
        from uuid import uuid4
        from adaptations.models import ActivityPreparation
        from .test_generation import configuration
        workspace=ActivityPreparation.objects.create(owner=self.teacher,source=self.original,
            configuration={**configuration(),'request_key':str(uuid4())},stage=3)
        content=activity_content()
        draft=ActivityAdaptation.objects.create(owner=self.teacher,source=self.original,activity_type=content['activity_type'],
            learning_objective=content['learning_objective'],educational_level='Primero',supports=content['supports'],
            content=content,status='draft',template_version='1.0.0')
        def concurrent_change(**kwargs):
            ActivityPreparation.objects.filter(pk=workspace.pk).update(revision=workspace.revision+1)
            return SimpleNamespace(adaptation=draft)
        self.client.force_login(self.teacher)
        with patch('adaptations.wizard.prepare_adaptation',side_effect=concurrent_change),patch('adaptations.wizard.generate_adaptation') as generate:
            response=self.client.post(reverse('adaptations:prepare',args=[self.original.pk]),
                {'action':'simulate','workspace_revision':workspace.revision})
        self.assertEqual(response.status_code,400);generate.assert_not_called()
        workspace.refresh_from_db();self.assertIsNone(workspace.adaptation_id)

    def test_cleanup_dry_run_preserves_selected_candidates_and_originals(self):
        from datetime import timedelta
        from django.core.management import call_command
        from django.utils import timezone
        from adaptations.models import ActivityPreparation,AdaptationVisualAsset
        selected=self.asset();unused=self.asset()
        ActivityPreparation.objects.create(owner=self.teacher,source=self.original,selected_assets=[str(selected.pk)])
        AdaptationVisualAsset.objects.filter(pk__in=[selected.pk,unused.pk]).update(created_at=timezone.now()-timedelta(days=31))
        call_command('purge_visual_preparations',stdout=io.StringIO())
        self.assertEqual(self.original.visual_candidates.count(),2)
        with self.captureOnCommitCallbacks(execute=True):call_command('purge_visual_preparations',apply=True,stdout=io.StringIO())
        self.assertEqual(list(self.original.visual_candidates.values_list('pk',flat=True)),[selected.pk])
        with self.original.original_file.open('rb') as original:self.assertEqual(original.read(),self.content)

    def test_student_images_require_assignment_published_revision_and_used_key(self):
        from adaptations.models import AdaptationVisualAttachment
        from adaptations.services.visual_assets import manifest_for
        from activities.models import Activity
        asset=self.asset();content=activity_content();content.update(schema_version=2,visual_assets=manifest_for({'img_1':asset}))
        content['items'][0]['visual']={'kind':'image','resource_key':'img_1','description':'Figura azul.'}
        activity=Activity.objects.create(owner=self.teacher,title='Prueba ficticia',is_active=False)
        activity.students.add(self.student)
        draft=ActivityAdaptation.objects.create(owner=self.teacher,source=self.original,activity=activity,
            activity_type=content['activity_type'],learning_objective=content['learning_objective'],educational_level='Primero',
            supports=content['supports'],content=content,status='draft',template_version='1.0.0')
        AdaptationVisualAttachment.objects.create(adaptation=draft,asset=asset,resource_key='img_1',sha256=asset.sha256)
        url=reverse('activities:visual',args=[activity.pk,'img_1'])+'?revision='+str(draft.revision)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(url).status_code,404)
        from django.utils import timezone
        from adaptations.models import review_keys
        ActivityAdaptation.objects.filter(pk=draft.pk).update(status='published',reviewed_revision=draft.revision,
            reviewer=self.teacher,reviewed_at=timezone.now(),review_checks=dict.fromkeys(review_keys(content),True))
        Activity.objects.filter(pk=activity.pk).update(is_active=True)
        self.assertEqual(self.client.get(url).status_code,200)
        self.assertEqual(self.client.get(url.replace('revision=1','revision=999')).status_code,404)
        self.assertEqual(self.client.get(reverse('adaptations:visual_candidate',args=[asset.pk])).status_code,404)
        activity.students.clear();self.assertEqual(self.client.get(url).status_code,404)
