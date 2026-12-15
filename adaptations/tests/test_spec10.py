import json
from pathlib import Path
from unittest.mock import patch, Mock
from uuid import uuid4
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase,override_settings
from django.urls import reverse
from google.genai import types
from adaptations.models import ActivityPreparation,ActivityAdaptation
from adaptations.schemas import validate_activity_content,validate_diagnostics
from adaptations.diagnostics import diagnostic_messages
from adaptations.visual_fields import VisualField
from adaptations.services.gemini import GeminiProvider,ProviderFailure,Proposal,validate_proposal
from adaptations.services.generation import prepare_adaptation,generate_adaptation
from adaptations.services.evaluation import evaluate_answer,public_content
from .content_fixtures import activity_content
from .test_generation import configuration
from .test_sources import SourceFixture
from .test_adaptable_packages import PackageFixture

FIXTURES=Path(__file__).parent/'fixtures/spec10'


@override_settings(GEMINI_ENABLED=True,GEMINI_MODEL='test-model',GEMINI_BACKEND='developer',GEMINI_API_KEY='fake-test-key')
class ProviderQualityTests(SimpleTestCase):
    def call(self,content):
        response=types.GenerateContentResponse.model_validate({'candidates':[{'finish_reason':'STOP','content':{'parts':[{'text':json.dumps(content)}]}}]})
        with patch('adaptations.services.gemini.genai.Client') as client:
            method=client.return_value.__enter__.return_value.models.generate_content;method.return_value=response
            return GeminiProvider().generate(configuration())

    def test_controlled_refusals_and_untrusted_issue_text(self):
        for reason,suggestion,code in [('insufficient_material',None,'insufficient_content'),('uncertain_visual',None,'visual_uncertain'),
                ('incompatible_format','elegir','format_suggested_elegir')]:
            with self.subTest(reason=reason),self.assertRaises(ProviderFailure) as error:
                self.call({'generation_issue':{'reason':reason,'suggested_format':suggestion}})
            self.assertEqual(error.exception.code,code)
        for value in [{'generation_issue':{'reason':'provider-secret','suggested_format':None}},
                {'generation_issue':{'reason':'uncertain_visual','suggested_format':None,'note':'private text'}},
                {'generation_issue':{'reason':'uncertain_visual','suggested_format':'elegir'}},
                {'title':'unexpected','generation_issue':{'reason':'uncertain_visual','suggested_format':None}}]:
            with self.subTest(value=value),self.assertRaises(ProviderFailure) as error:self.call(value)
            self.assertEqual(error.exception.code,'invalid_structure');self.assertNotIn('private',str(error.exception))

    def test_six_declared_geometries_and_server_evaluation(self):
        for fixture in json.loads((FIXTURES/'secuencias.json').read_text(encoding='utf-8')):
            content=activity_content('elegir');content.update(schema_version=2)
            item=content['items'][0];frames=[]
            for i,count in enumerate(fixture['counts']):
                visual={'kind':'tokens','count':count,'layout':fixture['layout'],'rows':fixture['rows'][i],
                    'columns':fixture['columns'][i],'description':'Distribución de fichas para comparar.'}
                if fixture['layout']=='positions':visual['positions']=[{'row':r,'column':c} for r,c in fixture['positions'][i]]
                frames.append({'label':f'Figura {i+1}','visual':visual})
            item.update(visual={'kind':'sequence','frames':frames,'description':'Etapas del patrón declarado.'},
                prompt='¿Cuántas fichas tendrá la figura siguiente según la construcción indicada?',
                options=[{'id':'esperada','label':str(fixture['next'])},{'id':'otra','label':str(fixture['next']+2)}],correct_option_id='esperada')
            saved=validate_activity_content(content)
            self.assertTrue(evaluate_answer(saved,item_id=item['id'],selection='esperada')['is_correct'])
            self.assertNotIn('correct_option_id',public_content(saved)['items'][0])

    def test_visual_field_errors_are_specific_and_diagnostics_safe(self):
        with self.assertRaises(ValidationError) as error:
            VisualField().clean(json.dumps({'kind':'tokens','count':65,'description':'Grupo de fichas.'}))
        self.assertIn('0 y 64',str(error.exception))
        content=activity_content();content.update(schema_version=2)
        content['items'][0]['visual']={'kind':'tokens','count':65,'description':'private input'}
        with self.assertRaises(ValidationError) as error:validate_activity_content(content)
        details=error.exception.diagnostics;validate_diagnostics(details)
        self.assertTrue(any('count' in d['path'] for d in details))
        self.assertIn('cantidad',' '.join(diagnostic_messages(details)))
        self.assertNotIn('private',' '.join(error.exception.messages))

    def test_new_proposal_display_order_does_not_resolve_the_exercise(self):
        content=activity_content('ordenar');item=content['items'][0]
        by_id={element['id']:element for element in item['elements']}
        item['elements']=[by_id[key] for key in item['correct_order']]
        old_order=list(item['correct_order'])
        result=validate_proposal(content,{'activity_type':'ordenar','learning_objective':content['learning_objective'],'supports':content['supports']})
        self.assertEqual(result['items'][0]['correct_order'],old_order)
        self.assertNotEqual([e['id'] for e in result['items'][0]['elements']],old_order)
        self.assertEqual([e['id'] for e in item['elements']],old_order)


@override_settings(ADAPTATION_ALLOW_SIMULATED_PROVIDER=True,GEMINI_ENABLED=False)
class GuidedQualityTests(PackageFixture,SourceFixture):
    def setUp(self):
        super().setUp();self.prepare_registry();self.original=self.source()
        self.client.force_login(self.teacher)

    def test_guide_and_readable_summary_are_read_only(self):
        workspace=ActivityPreparation.objects.create(owner=self.teacher,source=self.original,stage=2,
            configuration={**configuration(),'visual_mode':'text','request_key':str(uuid4())})
        url=reverse('adaptations:prepare',args=[self.original.pk])
        with patch('adaptations.wizard.prepare_adaptation') as generate:
            response=self.client.get(url)
            for text in ('operación y resultado','palabra y significado','seres vivos','acontecimientos cronológicos'):
                self.assertContains(response,text)
            response=self.client.get(url+'?stage=3');self.assertContains(response,'Texto educativo revisado')
            self.assertContains(response,'Instrucciones breves');generate.assert_not_called()
        workspace.refresh_from_db();self.assertEqual(workspace.revision,1)

    def test_provider_issue_preserves_source_settings_and_no_publication(self):
        job=prepare_adaptation(user=self.teacher,source=self.original,configuration=configuration(),request_key=uuid4(),simulated=True)
        provider=Mock();provider.generate.side_effect=ProviderFailure('visual_uncertain')
        result,code=generate_adaptation(job.pk,user=self.teacher,provider=provider)
        self.assertEqual((result.status,code),('error','visual_uncertain'))
        draft=ActivityAdaptation.objects.get(pk=job.adaptation_id)
        self.assertIsNone(draft.activity_id);self.assertEqual(draft.input_snapshot['reviewed_text'],configuration()['reviewed_text'])
        with self.original.original_file.open('rb') as original:self.assertEqual(original.read(),self.content)
