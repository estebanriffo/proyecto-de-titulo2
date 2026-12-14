"""Contadores canónicos de pistas con actividades y cuentas ficticias."""
from uuid import uuid4

from django.core.exceptions import ValidationError

from learning.hints import HINT_FAILURE_THRESHOLD, hint_states
from learning.models import StudentInteractionEvent
from learning.services import finish_run, record_interaction_event, submit_answer
from .fixtures import RunFixture


class HintStateTests(RunFixture):
    def enabled_run(self, kind="clasificar", hints=None):
        activity, _ = self.publication(
            kind, supports={**self.adaptation.supports, "graded_hints": True},
            hints=hints if hints is not None else ["Observa el ejemplo.", "Busca una característica común."],
        )
        run, _ = self.start(activity_id=activity.pk)
        return run

    def answer(self, run, unit=None, correct=False, event_id=None):
        return record_interaction_event(
            request=self.request(), run_id=run.pk, event_id=event_id or uuid4(),
            unit_key=unit or run.unit_manifest[0]["unit_key"], kind="answer",
            evaluated_correctness=correct,
        )

    def test_desbloquea_solo_al_tercer_error_en_los_cuatro_formatos(self):
        self.assertEqual(HINT_FAILURE_THRESHOLD, 3)
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            with self.subTest(kind=kind):
                run = self.enabled_run(kind)
                for count in range(5):
                    state = hint_states(run)[0]
                    self.assertEqual(state["failed_attempts"], count)
                    self.assertEqual(state["unlocked"], count >= 3)
                    self.assertEqual(state["hints_available"], 2)
                    self.assertEqual(state["next_hint_index"], 0)
                    self.answer(run)

    def test_errores_de_elementos_distintos_no_se_suman(self):
        for kind in ("relacionar", "clasificar"):
            with self.subTest(kind=kind):
                run = self.enabled_run(kind)
                first, second = [unit["unit_key"] for unit in run.unit_manifest]
                self.answer(run, first)
                self.answer(run, first)
                self.answer(run, second)
                self.assertEqual([state["failed_attempts"] for state in hint_states(run)], [2, 1])
                self.assertFalse(any(state["unlocked"] for state in hint_states(run)))
                self.answer(run, first)
                self.assertEqual([state["unlocked"] for state in hint_states(run)], [True, False])

    def test_aciertos_no_suman_errores_ni_reinician_el_contador(self):
        run = self.enabled_run()
        self.answer(run)
        self.answer(run, correct=True)
        self.answer(run)
        self.answer(run)
        self.answer(run, correct=True)
        self.assertEqual(hint_states(run)[0]["failed_attempts"], 3)
        self.assertTrue(hint_states(run)[0]["unlocked"])

    def test_reenvio_uuid_no_suma_y_recarga_conserva_el_estado(self):
        run = self.enabled_run()
        event_id = uuid4()
        self.answer(run, event_id=event_id)
        self.answer(run, event_id=event_id)
        before = hint_states(run)
        run.refresh_from_db()
        self.assertEqual(hint_states(run), before)
        self.assertEqual(before[0]["failed_attempts"], 1)

    def test_apoyo_deshabilitado_y_sin_pistas_no_desbloquean(self):
        disabled, _ = self.start()
        activity, _ = self.publication(hints=[])
        empty, _ = self.start(activity_id=activity.pk)
        for run in (disabled, empty):
            with self.subTest(run=run.pk):
                for _ in range(3):
                    self.answer(run)
                state = hint_states(run)[0]
                self.assertEqual(state["failed_attempts"], 3)
                self.assertEqual(state["hints_available"], 0)
                self.assertFalse(state["unlocked"])
                self.assertTrue(state["exhausted"])

    def test_solicitudes_de_pista_no_suman_errores_y_el_indice_es_por_unidad(self):
        run = self.enabled_run()
        key = run.unit_manifest[0]["unit_key"]
        for _ in range(3):
            self.answer(run)
        for index in range(2):
            StudentInteractionEvent.objects.create(run=run, unit_key=key, kind="hint", hint_index=index)
            state, other = hint_states(run)
            self.assertEqual(state["failed_attempts"], 3)
            self.assertEqual(state["next_hint_index"], index + 1)
            self.assertEqual(state["exhausted"], index == 1)
            self.assertEqual(other["next_hint_index"], 0)
            self.assertFalse(other["unlocked"])

    def test_actividades_no_comparten_contadores(self):
        run = self.enabled_run()
        for _ in range(3):
            self.answer(run)
        other_activity = self.enabled_run()
        self.assertTrue(hint_states(run)[0]["unlocked"])
        self.assertTrue(all(state["failed_attempts"] == 0 for state in hint_states(other_activity)))

    def test_otro_estudiante_no_hereda_errores_de_la_misma_actividad(self):
        run = self.enabled_run()
        for _ in range(3):
            self.answer(run)
        student = self.user("segundo-estudiante-pistas", "estudiante")
        run.activity.students.add(student)
        other, _ = self.start(activity_id=run.activity_id, request=self.request(user=student))
        self.assertTrue(all(state["failed_attempts"] == 0 for state in hint_states(other)))

    def test_nueva_practica_empieza_en_cero_sin_borrar_evidencia_anterior(self):
        run = self.enabled_run()
        for _ in range(3):
            self.answer(run)
        finish_run(request=self.request(), activity_id=run.activity_id, run_id=run.pk)
        following, _ = self.start(activity_id=run.activity_id)
        self.assertNotEqual(following.pk, run.pk)
        self.assertEqual(hint_states(run)[0]["failed_attempts"], 3)
        self.assertTrue(all(state["failed_attempts"] == 0 for state in hint_states(following)))

    def test_entrada_invalida_no_cuenta_y_proyeccion_no_muta_ni_revela_textos(self):
        run = self.enabled_run()
        with self.assertRaises(ValidationError):
            submit_answer(request=self.request(), activity_id=run.activity_id, run_id=run.pk,
                event_id=uuid4(), item_id="ejercicio_1", element_id="oveja", selection="inexistente")
        self.assertEqual(run.events.count(), 0)
        with self.assertNumQueries(1):
            states = hint_states(run)
        self.assertEqual(set(states[0]), {
            "unit_key", "failed_attempts", "hints_available", "unlocked", "next_hint_index", "exhausted",
        })
        self.assertFalse(run.events.exists())
        self.assertEqual(states[0]["failed_attempts"], 0)
