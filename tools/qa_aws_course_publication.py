"""Prueba optativa de escritura para el lote ficticio autorizado en Learner Lab.

Usa HTTPS real, CSRF y sesiones temporales de cuentas ficticias sin contraseña.
No prueba el inicio de sesión por contraseña ni la verificación de esas cuentas.
El administrador asigna sus roles y publica la copia desde el navegador.
"""
import argparse
from copy import deepcopy
import io
import ipaddress
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

STATE_PATH = Path('/var/lib/aprendo/qa-cursos-20261222.json')
RESULTS_PATH = Path('/var/lib/aprendo/qa-cursos-20261222-results.json')
BATCH = 'aws-qa-cursos-20261222'
COURSE_NAME = 'PRUEBA AWS QA 20261222 - Matematica'


class FixtureHTTPS:
    def __init__(self, user, settings):
        import httpx2
        from django.test import Client
        assert user.email.endswith('@aprendo.example') and user.email.startswith('qa.aws.20261222.')
        assert not user.has_usable_password() and not user.is_superuser and not user.is_staff
        self.origin = settings.SITE_URL
        self.bootstrap = Client()
        self.bootstrap.force_login(user, backend='django.contrib.auth.backends.ModelBackend')
        self.session_key = self.bootstrap.session.session_key
        self.client = httpx2.Client(base_url=self.origin, follow_redirects=False, timeout=30, trust_env=False)
        self.client.cookies.set(settings.SESSION_COOKIE_NAME, self.session_key,
                               domain=urlsplit(self.origin).hostname, path='/')
        self.get('/accounts/home/')

    def get(self, path):
        assert path.startswith('/') and not path.startswith('//')
        return self.client.get(path)

    def post(self, path, data, files=None, csrf=True):
        assert path.startswith('/') and not path.startswith('//')
        body = dict(data)
        if csrf:
            body['csrfmiddlewaretoken'] = self.client.cookies.get('csrftoken')
            assert body['csrfmiddlewaretoken'], 'Falta CSRF en la sesion ficticia.'
        return self.client.post(path, data=body, files=files,
            headers={'Origin': self.origin, 'Referer': self.origin + path})

    def close(self):
        from django.contrib.sessions.models import Session
        try:
            self.client.close()
        finally:
            Session.objects.filter(session_key=self.session_key).delete()


class Audit:
    def __init__(self, settings):
        from accounts.models import User
        self.settings = settings
        self.state = json.loads(STATE_PATH.read_text())
        assert self.state['batch'] == BATCH
        self.results = json.loads(RESULTS_PATH.read_text()) if RESULTS_PATH.exists() else {}
        self.clients = {}
        expected = {'teacher': 'docente', 'student': 'estudiante',
                    'outsider': 'estudiante', 'other_teacher': 'docente'}
        try:
            for label, role in expected.items():
                user = User.objects.get(pk=self.state['users'][label])
                assert list(user.groups.values_list('name', flat=True)) == [role], 'Roles ficticios pendientes.'
                self.clients[label] = FixtureHTTPS(user, settings)
        except BaseException:
            self.close()
            raise

    def save(self):
        STATE_PATH.write_text(json.dumps(self.state, ensure_ascii=False), encoding='utf-8')
        RESULTS_PATH.write_text(json.dumps(self.results, ensure_ascii=False, indent=2), encoding='utf-8')
        os.chmod(STATE_PATH, 0o660)
        os.chmod(RESULTS_PATH, 0o660)

    def check(self, name, condition, status=None):
        self.results[name] = {'passed': bool(condition), 'status': status}
        self.save()
        assert condition, name + (' HTTP=' + str(status) if status is not None else '')
        print('OK', name, status if status is not None else '', flush=True)

    def response(self, name, response, expected):
        self.check(name, response.status_code == expected, response.status_code)
        return response

    def close(self):
        for client in self.clients.values():
            client.close()

    def course(self):
        from courses.models import Course
        return Course.objects.get(pk=self.state['course_id'], owner_id=self.state['users']['teacher'])

    def membership(self, label, active):
        course = self.course()
        operation = 'add' if active else 'remove'
        return self.clients['teacher'].post(f'/courses/{course.pk}/students/{operation}/',
            {'revision': course.revision, 'student_id': self.state['users'][label], 'confirm': 'on'})

    def courses(self):
        from courses.models import Course, CourseMembership
        teacher = self.clients['teacher']
        for label, key, name in (('teacher', 'course_id', COURSE_NAME),
                                  ('other_teacher', 'other_course_id', COURSE_NAME + ' - Comparacion')):
            if key not in self.state:
                self.response('formulario_curso_' + label, self.clients[label].get('/courses/new/'), 200)
                result = self.clients[label].post('/courses/new/', {'name': name,
                    'description': 'Datos ficticios de QA. No usar con estudiantes reales.'})
                self.response('crear_curso_' + label, result, 302)
                course = Course.objects.get(owner_id=self.state['users'][label], name=name)
                self.state[key] = str(course.pk)
                self.save()
        course = self.course()
        count = Course.objects.filter(owner=course.owner).count()
        self.response('rechazar_nombre_duplicado', teacher.post('/courses/new/',
            {'name': course.name.upper(), 'description': 'Intento duplicado de prueba.'}), 400)
        self.check('duplicado_no_crea_curso', Course.objects.filter(owner=course.owner).count() == count)
        path = f'/courses/{course.pk}/'
        self.response('otro_docente_no_ve_curso', self.clients['other_teacher'].get(path), 404)
        self.response('alumno_no_administra_cursos', self.clients['student'].get('/courses/'), 403)
        before = CourseMembership.objects.filter(course=course, is_active=True).count()
        self.response('buscar_alumno', teacher.post(path + 'students/search/',
            {'email': 'qa.aws.20261222.alumno@aprendo.example'}), 200)
        self.check('buscar_no_incorpora', CourseMembership.objects.filter(course=course, is_active=True).count() == before)
        self.response('buscar_alumno_inexistente', teacher.post(path + 'students/search/',
            {'email': 'qa.aws.20261222.no-existe@aprendo.example'}), 400)
        self.response('incorporacion_exige_confirmacion', teacher.post(path + 'students/add/',
            {'revision': course.revision, 'student_id': self.state['users']['student']}), 400)
        self.response('incorporar_alumno', self.membership('student', True), 302)
        self.check('alumno_incorporado', CourseMembership.objects.filter(course=course,
            student_id=self.state['users']['student'], is_active=True).exists())
        self.response('revision_obsoleta_no_sobrescribe', teacher.post(path + 'edit/',
            {'name': 'NO GUARDAR', 'description': '', 'revision': 1}), 409)
        course.refresh_from_db()
        self.check('curso_conserva_nombre', course.name.startswith(COURSE_NAME))
        self.response('editar_curso', teacher.post(path + 'edit/', {'name': COURSE_NAME + ' - Revisado',
            'description': 'Prueba tecnica: contar hasta tres. Solo datos ficticios.', 'revision': course.revision}), 302)
        course.refresh_from_db()
        self.response('docente_no_se_incorpora_como_alumno', teacher.post(path + 'students/add/',
            {'student_id': self.state['users']['other_teacher'], 'confirm': 'on', 'revision': course.revision}), 400)
        self.response('post_sin_csrf_rechazado', teacher.post(path + 'edit/',
            {'name': 'NO GUARDAR', 'revision': course.revision}, csrf=False), 403)
        for name, route in (('admin', '/admin/'), ('actividades', '/activities/manage/'),
                            ('materiales', '/activities/adaptations/'), ('invitaciones', '/accounts/invitations/')):
            self.response('alumno_sin_acceso_' + name, self.clients['student'].get(route), 403)

    def prepare(self):
        from docx import Document
        from PIL import Image
        from accounts.models import User
        from adaptations.models import AdaptationSource, ActivityAdaptation, review_keys
        from adaptations.schemas import SUPPORT_KEYS
        from adaptations.services.godot import visual_template_version
        from courses.models import CourseMembership
        teacher = self.clients['teacher']
        if 'source_id' not in self.state:
            document = Document()
            document.add_paragraph('PRUEBA AWS QA: contar hasta tres mediante fichas.')
            document.add_paragraph('Se muestran tres fichas circulares azules en una fila. Elegir entre 2 y 3.')
            data = io.BytesIO(); document.save(data)
            self.response('subir_word_ficticio', teacher.post('/activities/adaptations/new/?guided=1', {},
                files={'material': ('qa-fichas.docx', data.getvalue(),
                    'application/vnd.openxmlformats-officedocument.wordprocessingml.document')}), 302)
            source = AdaptationSource.objects.filter(owner_id=self.state['users']['teacher']).latest('created_at')
            self.state['source_id'] = str(source.pk); self.save()
        source = AdaptationSource.objects.get(pk=self.state['source_id'], owner_id=self.state['users']['teacher'])
        if 'draft_id' not in self.state:
            content = {'schema_version': 2, 'activity_type': 'elegir',
                'title': 'PRUEBA AWS QA - Cuenta tres fichas',
                'description': 'Actividad ficticia de QA; no representa validacion pedagogica PIE.',
                'learning_objective': 'Contar hasta tres mediante fichas.',
                'instructions': 'Observa las fichas y elige la cantidad.',
                'worked_example': 'Una ficha representa una unidad.',
                'supports': dict.fromkeys(SUPPORT_KEYS, False), 'visual_assets': {},
                'items': [{'id': 'conteo_1', 'prompt': 'Cuantas fichas ves?', 'hints': [],
                    'feedback_correct': 'Contaste las tres fichas.',
                    'feedback_incorrect': 'Cuenta cada ficha una sola vez.',
                    'options': [{'id': 'dos', 'label': '2'}, {'id': 'tres', 'label': '3'}],
                    'correct_option_id': 'tres',
                    'visual': {'kind': 'tokens', 'count': 3, 'description': 'Tres fichas circulares azules en una fila.'}}]}
            draft = ActivityAdaptation.objects.create(owner=User.objects.get(pk=self.state['users']['teacher']),
                source=source, activity_type='elegir', learning_objective=content['learning_objective'],
                educational_level='Primero basico - prueba tecnica', supports=content['supports'],
                input_snapshot=deepcopy(source.normalized_content), content=content, status='draft',
                template_version=visual_template_version(), model_id='qa-fixed-example')
            self.state['draft_id'] = str(draft.pk); self.save()
        draft = ActivityAdaptation.objects.get(pk=self.state['draft_id'], owner_id=self.state['users']['teacher'])
        path = f'/activities/adaptations/{draft.pk}/publish/'
        self.response('formulario_publicacion', teacher.get(path), 200)
        if not draft.publication_settings:
            self.response('portada_invalida_no_prepara', teacher.post(path,
                {'action': 'prepare', 'revision': draft.revision, 'courses': [self.state['course_id']]},
                files={'image': ('invalida.png', b'no-es-imagen', 'image/png')}), 200)
            draft.refresh_from_db(); self.check('portada_invalida_sin_copia', draft.activity_id is None)
            image = io.BytesIO(); Image.new('RGB', (320, 200), '#164f89').save(image, 'PNG')
            self.response('curso_ajeno_no_seleccionable', teacher.post(path,
                {'action': 'prepare', 'revision': draft.revision, 'courses': [self.state['other_course_id']]},
                files={'image': ('portada.png', image.getvalue(), 'image/png')}), 200)
            self.response('preparar_portada_y_curso', teacher.post(path,
                {'action': 'prepare', 'revision': draft.revision, 'courses': [self.state['course_id']]},
                files={'image': ('portada.png', image.getvalue(), 'image/png')}), 302)
        draft.refresh_from_db()
        self.state['activity_id'] = str(draft.activity_id); self.save()
        self.check('preparacion_no_publica', not draft.activity.is_active)
        self.response('rubrica_incompleta_no_publica', teacher.post(path,
            {'action': 'publish', 'revision': draft.revision}), 200)
        draft.refresh_from_db(); self.check('sin_rubrica_conserva_borrador', draft.status == 'draft')
        self.response('cambio_padron_de_prueba', self.membership('outsider', True), 302)
        checks = dict.fromkeys(review_keys(draft.content), 'on')
        self.response('padron_modificado_exige_revisar', teacher.post(path,
            {'action': 'publish', 'revision': draft.revision, **checks}), 409)
        self.response('retirar_alumno_ajeno_de_prueba', self.membership('outsider', False), 302)
        draft.refresh_from_db()
        self.response('actualizar_preparacion_del_padron', teacher.post(path,
            {'action': 'prepare', 'revision': draft.revision, 'courses': [self.state['course_id']]}), 302)
        self.check('solo_un_alumno_habilitado', CourseMembership.objects.filter(
            course_id=self.state['course_id'], is_active=True).count() == 1)
        print('LISTO_PARA_REVISION_EN_NAVEGADOR', path, flush=True)

    def access(self):
        import hashlib
        from adaptations.models import ActivityAdaptation, review_keys
        from courses.models import Course, CourseActivityAssignment
        draft = ActivityAdaptation.objects.get(pk=self.state['draft_id'])
        self.check('publicada_desde_navegador', draft.status == 'published' and draft.activity.is_active)
        digest = hashlib.sha256(json.dumps(draft.content, sort_keys=True).encode()).hexdigest()
        activity = draft.activity
        teacher, student, outsider = (self.clients[key] for key in ('teacher', 'student', 'outsider'))
        self.check('asignacion_solo_por_curso', not activity.students.exists() and
            CourseActivityAssignment.objects.filter(course_id=self.state['course_id'], activity=activity, is_active=True).exists())
        path = f'/activities/{activity.pk}/'
        self.response('alumno_del_curso_abre_actividad', student.get(path), 200)
        response = self.response('contenido_publico_estudiantil', student.get(path + 'content/'), 200)
        def no_answers(value):
            forbidden = {'correct_option_id', 'correct_order', 'solution_pairs', 'solution_categories'}
            if isinstance(value, dict):
                return not forbidden.intersection(value) and all(no_answers(v) for v in value.values())
            return not isinstance(value, list) or all(no_answers(v) for v in value)
        self.check('contenido_no_revela_soluciones', no_answers(response.json()))
        self.response('portada_para_alumno_autorizado', student.get(path + 'cover/'), 200)
        self.response('alumno_ajeno_sin_actividad', outsider.get(path), 404)
        self.response('alumno_ajeno_sin_contenido', outsider.get(path + 'content/'), 404)
        self.response('otro_docente_no_modifica_borrador', self.clients['other_teacher'].get(
            f'/activities/adaptations/drafts/{draft.pk}/edit/'), 404)
        before = activity.__class__.objects.count()
        self.response('reenvio_publicacion_idempotente', teacher.post(
            f'/activities/adaptations/{draft.pk}/publish/', {'action': 'publish',
                'revision': draft.revision, **dict.fromkeys(review_keys(draft.content), 'on')}), 302)
        self.check('reenvio_no_duplica_actividad', activity.__class__.objects.count() == before)
        self.response('retirar_miembro', self.membership('student', False), 302)
        self.response('retiro_revoca_acceso', student.get(path + 'content/'), 404)
        self.response('reincorporar_miembro', self.membership('student', True), 302)
        self.response('reincorporacion_restaura_acceso', student.get(path + 'content/'), 200)
        course = self.course()
        base = f'/courses/{course.pk}/activities/'
        self.response('retirar_asignacion', teacher.post(base + 'remove/',
            {'revision': course.revision, 'activity_id': str(activity.pk), 'confirm': 'on'}), 302)
        self.response('retiro_asignacion_revoca_acceso', student.get(path), 404)
        course.refresh_from_db()
        self.response('restaurar_asignacion', teacher.post(base + 'assign/',
            {'revision': course.revision, 'activity_id': str(activity.pk), 'confirm': 'on'}), 302)
        self.response('asignacion_restaura_acceso', student.get(path), 200)
        other = Course.objects.get(pk=self.state['other_course_id'])
        if other.is_active:
            self.response('archivar_curso_comparacion', self.clients['other_teacher'].post(
                f'/courses/{other.pk}/archive/', {'revision': other.revision, 'confirm': 'on'}), 302)
        other.refresh_from_db(); self.check('curso_comparacion_archivado', not other.is_active)
        draft.refresh_from_db()
        self.check('contenido_publicado_inmutable', hashlib.sha256(
            json.dumps(draft.content, sort_keys=True).encode()).hexdigest() == digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, choices=('courses', 'prepare', 'access'))
    parser.add_argument('--allow-fixture-write', action='store_true')
    args = parser.parse_args()
    if not args.allow_fixture_write or os.name != 'posix' or not STATE_PATH.is_file():
        raise SystemExit('Requiere el lote ficticio autorizado de la EC2 y --allow-fixture-write.')
    import environ
    environ.Env.read_env('/etc/aprendo/production.env', overwrite=True)
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.learner_lab_settings'
    import django
    django.setup()
    from django.conf import settings
    assert not settings.DEBUG and urlsplit(settings.SITE_URL).scheme == 'https'
    assert ipaddress.IPv4Address(urlsplit(settings.SITE_URL).hostname).is_global
    audit = Audit(settings)
    try:
        getattr(audit, args.stage)()
        print('FASE_OK', args.stage, 'COMPROBACIONES_OK', sum(v['passed'] for v in audit.results.values()), flush=True)
    finally:
        audit.close()


if __name__ == '__main__':
    main()
