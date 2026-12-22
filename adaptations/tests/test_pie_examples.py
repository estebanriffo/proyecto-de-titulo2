"""Oráculos de las muestras ficticias para revisión PIE; no validación pedagógica."""
import json
from itertools import permutations
from pathlib import Path

from django.test import SimpleTestCase

from adaptations.schemas import validate_activity_content
from adaptations.services.evaluation import evaluate_answer, public_content


CASES = Path(__file__).resolve().parents[2] / "docs/validacion-pie/actividades-ficticias.json"


class PieExampleTests(SimpleTestCase):
    def setUp(self):
        self.cases = {case['id']: case['content'] for case in json.loads(CASES.read_text(encoding='utf-8'))['cases']}

    def test_las_cuatro_muestras_respetan_el_contrato_visual_y_los_apoyos(self):
        self.assertEqual(set(self.cases), {'relacionar', 'clasificar', 'elegir', 'ordenar'})
        for kind, content in self.cases.items():
            with self.subTest(kind=kind):
                validated = validate_activity_content(content)
                self.assertEqual(validated['activity_type'], kind)
                self.assertTrue(validated['supports']['graded_hints'])
                self.assertTrue(validated['worked_example'])
                self.assertTrue(all(item['hints'] for item in validated['items']))

    def test_relacionar_evalua_todas_las_combinaciones_por_cantidad(self):
        content = self.cases['relacionar']; item = content['items'][0]
        for left in item['left']:
            for right in item['right']:
                result = evaluate_answer(content, item_id=item['id'], element_id=left['id'], selection=right['id'])
                self.assertEqual(result['is_correct'], left['visual']['count'] == int(right['label']))

    def test_clasificar_evalua_todas_las_combinaciones_por_forma(self):
        content = self.cases['clasificar']; item = content['items'][0]
        shape_labels = {'circle': 'Círculos', 'square': 'Cuadrados'}
        for element in item['elements']:
            for category in item['categories']:
                result = evaluate_answer(content, item_id=item['id'], element_id=element['id'], selection=category['id'])
                self.assertEqual(result['is_correct'], shape_labels[element['visual']['shape']] == category['label'])

    def test_elegir_compara_geometria_y_siguiente_cantidad(self):
        content = self.cases['elegir']; item = content['items'][0]
        frames = [frame['visual'] for frame in item['visual']['frames']]
        for frame in frames:
            self.assertEqual(frame['count'], frame['rows'] * frame['columns'])
            self.assertEqual(frame['columns'], 2)
        quantities = [frame['count'] for frame in frames]
        self.assertEqual(quantities, [2, 4, 6])
        expected = quantities[-1] + (quantities[-1] - quantities[-2])
        for option in item['options']:
            result = evaluate_answer(content, item_id=item['id'], selection=option['id'])
            self.assertEqual(result['is_correct'], int(option['label']) == expected)

    def test_ordenar_acepta_solo_la_permutacion_numerica_ascendente(self):
        content = self.cases['ordenar']; item = content['items'][0]
        values = {element['id']: int(element['label']) for element in item['elements']}
        self.assertNotEqual([values[e['id']] for e in item['elements']], sorted(values.values()))
        accepted = 0
        for selection in permutations(values):
            result = evaluate_answer(content, item_id=item['id'], selection=list(selection))
            self.assertEqual(result['is_correct'], [values[key] for key in selection] == sorted(values.values()))
            accepted += result['is_correct']
        self.assertEqual(accepted, 1)

    def test_proyeccion_al_alumno_no_expone_soluciones_pistas_ni_feedback_privado(self):
        private_keys = {'solution_pairs', 'solution_categories', 'correct_option_id', 'correct_order',
            'hints', 'feedback_correct', 'feedback_incorrect'}
        def check(node):
            if isinstance(node, dict):
                self.assertFalse(private_keys.intersection(node))
                for value in node.values(): check(value)
            elif isinstance(node, list):
                for value in node: check(value)
        for content in self.cases.values(): check(public_content(content))
