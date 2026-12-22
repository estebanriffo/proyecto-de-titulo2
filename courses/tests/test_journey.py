"""Recorrido HTTP entre módulos con CSRF, correo e IA de prueba explícitos."""
import io
import json
import re
import tempfile
from pathlib import Path
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TransactionTestCase, override_settings
from django.urls import reverse
from docx import Document
from PIL import Image

from accounts.models import User
from activities.models import Activity
from adaptations.models import AdaptationSource, ActivityPreparation, ActivityAdaptation, GeminiRequest, review_keys
from adaptations.schemas import SUPPORT_KEYS
from adaptations.tests.test_adaptable_packages import PackageFixture
from courses.models import Course
from learning.metrics import run_metrics
from learning.models import LearningAnalysis, StudentActivityRun


@override_settings(
    GEMINI_ENABLED=False, ADAPTATION_ALLOW_SIMULATED_PROVIDER=True,
    GEMINI_REQUESTS_PER_MINUTE=20, GEMINI_REQUESTS_PER_DAY=100,
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    SITE_URL='http://localhost', SECURE_SSL_REDIRECT=False,
)
class ClassroomJourneyTests(PackageFixture, TransactionTestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory(prefix='aprendo-journey-')
        self.addCleanup(directory.cleanup)
        root=Path(directory.name)
        local=override_settings(ADAPTATION_STORAGE_ROOT=root/'sources', GODOT_ACTIVITIES_ROOT=root/'activities')
        local.enable();self.addCleanup(local.disable)
        self.prepare_registry()
        for role in ('docente','estudiante','administrador'):
            Group.objects.get_or_create(name=role)
        self.password='Prueba-Recorrido-2026!Ficticio'
        self.teacher=self.account('docente','docente')
        self.other=self.account('otro','docente')
        self.admin=self.account('admin','administrador',is_staff=True,is_superuser=True)
        self.teacher_client=self.client_for(self.teacher)
        self.student_email='alumno.recorrido@aprendo.example'

    def account(self,name,role,**flags):
        user=User.objects.create_user(f'{name}.recorrido@aprendo.example',self.password,**flags)
        user.groups.add(Group.objects.get(name=role))
        EmailAddress.objects.create(user=user,email=user.email,primary=True,verified=True)
        return user

    def client_for(self,user=None):
        client=Client(enforce_csrf_checks=True,HTTP_HOST='localhost')
        if user:client.force_login(user)
        client.get(reverse('account_login'),follow=True)
        return client

    def post(self,client,url,data,*,status=302,json_body=False):
        headers={'HTTP_X_CSRFTOKEN':client.cookies['csrftoken'].value,'HTTP_ORIGIN':'http://localhost'}
        response=client.post(url,json.dumps(data),content_type='application/json',**headers) if json_body else client.post(url,data,**headers)
        self.assertEqual(response.status_code,status,(url,response.content[:600]))
        return response

    def onboard(self):
        self.post(self.teacher_client,reverse('accounts:invitations'),{'email':self.student_email})
        self.assertFalse(User.objects.filter(email=self.student_email).exists())
        token=re.search(r'/accept/([A-Za-z0-9_-]+)/',mail.outbox[-1].body).group(1)
        url=reverse('accounts:invitation_accept',args=[token])
        client=self.client_for()
        self.assertEqual(client.get(url).status_code,200)
        self.post(client,url,{'new_password1':'123','new_password2':'123'},status=200)
        self.assertFalse(User.objects.filter(email=self.student_email).exists())
        self.post(client,url,{'new_password1':self.password,'new_password2':self.password})
        self.student=User.objects.get(email=self.student_email)
        self.assertTrue(EmailAddress.objects.get(user=self.student,primary=True).verified)
        self.assertFalse(self.student.groups.exists())
        self.assertEqual(client.get(url).status_code,400)
        self.post(client,reverse('account_login'),{'login':self.student_email,'password':self.password})
        self.assertRedirects(client.get(reverse('accounts:authorized')),reverse('accounts:pending'))
        admin=self.client_for(self.admin)
        self.post(admin,reverse('admin:accounts_user_change',args=[self.student.pk]),
                  {'is_active':'on','groups':[Group.objects.get(name='estudiante').pk],'_save':'Guardar'})
        self.assertEqual(client.get(reverse('accounts:authorized')).status_code,200)
        self.student_client=client
        self.post(self.teacher_client,reverse('courses:create'),{'name':'Matemáticas de prueba','description':'Datos ficticios.'})
        self.course=Course.objects.get(owner=self.teacher)
        self.post(self.teacher_client,reverse('courses:student_search',args=[self.course.pk]),{'email':self.student_email},status=200)
        self.post(self.teacher_client,reverse('courses:add_student',args=[self.course.pk]),
                  {'revision':self.course.revision,'student_id':self.student.pk,'confirm':'on'})

    def create_and_publish(self,kind):
        buffer=io.BytesIO();doc=Document();doc.add_paragraph('Material ficticio para probar actividades y sus apoyos.');doc.save(buffer)
        uploaded=SimpleUploadedFile('material.docx',buffer.getvalue())
        response=self.post(self.teacher_client,reverse('adaptations:new')+'?guided=1',{'material':uploaded})
        source=AdaptationSource.objects.get(pk=response.url.split('/sources/')[1].split('/')[0])
        url=reverse('adaptations:prepare',args=[source.pk])
        self.post(self.teacher_client,url,{
            'action':'settings','workspace_revision':0,'request_key':str(uuid4()),
            'input_mode':'text','reviewed_text':'Material ficticio educativo. Clasifica animales y frutas, relaciona elementos u ordena pasos.',
            'learning_objective':'Reconocer relaciones entre elementos.','educational_level':'Primero básico',
            'activity_type':kind,'visual_mode':'text','supports':list(SUPPORT_KEYS),
        })
        workspace=ActivityPreparation.objects.get(source=source)
        self.post(self.teacher_client,url,{'action':'simulate','workspace_revision':workspace.revision})
        draft=ActivityAdaptation.objects.get(source=source)
        self.assertIsNone(draft.activity_id)
        self.assertIsNone(draft.reviewed_revision)
        jobs=GeminiRequest.objects.count()
        self.post(self.teacher_client,url,{'action':'simulate','workspace_revision':workspace.revision})
        self.assertEqual(GeminiRequest.objects.count(),jobs)
        content={**draft.content,'title':f'Recorrido {kind}'}
        self.post(self.teacher_client,reverse('adaptations:state',args=[draft.pk]),
                  {'revision':draft.revision,'content':content,'educational_level':draft.educational_level},status=200,json_body=True)
        draft.refresh_from_db()
        self.assertEqual(draft.content['title'],content['title'])
        self.assertEqual(self.teacher_client.get(reverse('adaptations:draft_preview',args=[draft.pk])).status_code,200)
        cover=io.BytesIO();Image.new('RGB',(16,20),'#ffb632').save(cover,format='PNG')
        publication=reverse('adaptations:publish',args=[draft.pk])
        self.post(self.teacher_client,publication,{'action':'prepare','revision':draft.revision,
                  'courses':[self.course.pk],'image':SimpleUploadedFile('portada.png',cover.getvalue())})
        draft.refresh_from_db();self.assertFalse(draft.activity.is_active)
        self.post(self.teacher_client,publication,{'action':'publish','revision':draft.revision},status=200)
        draft.refresh_from_db();self.assertEqual(draft.status,'draft')
        self.post(self.teacher_client,publication,{'action':'publish','revision':draft.revision,
                  **dict.fromkeys(review_keys(draft.content),'on')})
        draft.refresh_from_db();self.assertTrue(draft.activity.is_active)
        self.assertFalse(draft.activity.students.exists())
        return draft

    def start(self,draft):
        activity=draft.activity
        self.assertContains(self.student_client.get(reverse('activities:list')),activity.title)
        self.assertEqual(self.student_client.get(reverse('activities:play',args=[activity.pk])).status_code,200)
        public=self.student_client.get(reverse('activities:content',args=[activity.pk]))
        for private in ['correct_option_id','solution_pairs','solution_categories','correct_order']:
            self.assertNotIn(private,public.content.decode())
        response=self.post(self.student_client,reverse('activities:runs',args=[activity.pk]),
                           {'request_key':str(uuid4())},status=200,json_body=True)
        return StudentActivityRun.objects.get(pk=response.json()['run_id'])

    def answer(self,draft,run,item,selection,element=None):
        data={'run_id':str(run.pk),'event_id':str(uuid4()),'item_id':item['id'],'selection':selection}
        if element:data['element_id']=element
        url=reverse('activities:attempt',args=[draft.activity_id])
        result=self.post(self.student_client,url,data,status=200,json_body=True).json()
        count=run.events.count()
        replay=self.post(self.student_client,url,data,status=200,json_body=True).json()
        self.assertFalse(replay['created']);self.assertEqual(run.events.count(),count)
        return result

    def finish_and_review(self,draft,run):
        result=self.post(self.student_client,reverse('activities:finish',args=[draft.activity_id,run.pk]),{},status=200,json_body=True).json()
        self.assertTrue(result['metrics']['fully_resolved'])
        self.assertContains(self.student_client.get(reverse('accounts:progress')),draft.activity.title)
        self.assertContains(self.teacher_client.get(reverse('learning:results')),draft.activity.title)
        call_command('process_learning_analyses',once=True,simulated=True,limit=10,stdout=io.StringIO())
        report=LearningAnalysis.objects.get(trigger_run=run)
        self.assertEqual(report.status,'draft')
        self.post(self.teacher_client,reverse('learning:review_analysis',args=[report.pk]),
                  {'revision':report.revision,'confirmed':'on'})
        report.refresh_from_db();self.assertEqual(report.status,'reviewed')
        return report

    def test_invitation_to_course_hint_progress_report_and_revocation(self):
        self.onboard();draft=self.create_and_publish('clasificar');run=self.start(draft)
        item=draft.content['items'][0];first=item['solution_categories'][0]
        hint_url=reverse('activities:hint',args=[draft.activity_id])
        hint={'run_id':str(run.pk),'event_id':str(uuid4()),'unit_key':item['id']+':'+first['element_id'],'hint_index':0}
        self.post(self.student_client,hint_url,hint,status=400,json_body=True)
        wrong=next(c['id'] for c in item['categories'] if c['id']!=first['category_id'])
        for _ in range(3):self.assertFalse(self.answer(draft,run,item,wrong,first['element_id'])['is_correct'])
        self.post(self.student_client,hint_url,hint,status=200,json_body=True)
        for pair in item['solution_categories']:
            self.assertTrue(self.answer(draft,run,item,pair['category_id'],pair['element_id'])['is_correct'])
        report=self.finish_and_review(draft,run)
        metrics=run_metrics(run)
        self.assertEqual((metrics['units_resolved'],metrics['incorrect_attempts'],metrics['hints_requested']),(2,3,1))
        self.assertEqual(run.events.count(),6)
        for path in ['courses:list','adaptations:list','accounts:invitations','learning:results']:
            self.assertEqual(self.student_client.get(reverse(path)).status_code,403)
        report_url=reverse('learning:analysis_status',args=[report.pk])
        self.assertEqual(self.client_for(self.other).get(report_url).status_code,404)
        self.course.refresh_from_db()
        self.post(self.teacher_client,reverse('courses:remove_student',args=[self.course.pk]),
                  {'revision':self.course.revision,'student_id':self.student.pk,'confirm':'on'})
        self.assertEqual(self.student_client.get(reverse('activities:play',args=[draft.activity_id])).status_code,404)
        self.assertNotContains(self.student_client.get(reverse('accounts:progress')),draft.activity.title)
        self.assertEqual(self.teacher_client.get(report_url).status_code,404)
        self.assertTrue(StudentActivityRun.objects.filter(pk=run.pk).exists())
        self.assertEqual(run.events.count(),6)

    def test_four_formats_complete_and_review_reports_through_course(self):
        self.onboard()
        for kind in ['relacionar','clasificar','elegir','ordenar']:
            with self.subTest(kind=kind):
                draft=self.create_and_publish(kind);run=self.start(draft)
                for item in draft.content['items']:
                    if kind=='relacionar':answers=[(p['left_id'],p['right_id']) for p in item['solution_pairs']]
                    elif kind=='clasificar':answers=[(p['element_id'],p['category_id']) for p in item['solution_categories']]
                    elif kind=='elegir':answers=[(None,item['correct_option_id'])]
                    else:answers=[(None,item['correct_order'])]
                    for element,selection in answers:
                        self.assertTrue(self.answer(draft,run,item,selection,element)['is_correct'])
                self.finish_and_review(draft,run)
                self.assertEqual(run.events.count(),run_metrics(run)['units_expected'])
