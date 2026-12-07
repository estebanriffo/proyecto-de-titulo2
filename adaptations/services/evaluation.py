"""Evaluación de selecciones transitorias y proyección pública sin soluciones."""
from copy import deepcopy

from django.core.exceptions import ValidationError

from adaptations.schemas import validate_activity_content


def public_content(content):
    result = deepcopy(validate_activity_content(content))
    for item in result["items"]:
        for key in ("solution_pairs", "solution_categories", "correct_option_id", "correct_order", "hints", "feedback_correct", "feedback_incorrect"):
            item.pop(key, None)
    return result


def evaluate_answer(content, *, item_id, selection, element_id=None):
    content = validate_activity_content(content)
    item = next((item for item in content["items"] if item["id"] == item_id), None)
    if item is None:
        raise ValidationError("El ejercicio no pertenece a esta actividad.")
    kind = content["activity_type"]
    if kind in {"relacionar", "clasificar"}:
        left = item["left"] if kind == "relacionar" else item["elements"]
        right = item["right"] if kind == "relacionar" else item["categories"]
        if (not isinstance(element_id, str) or element_id not in {element["id"] for element in left}
                or not isinstance(selection, str) or selection not in {element["id"] for element in right}):
            raise ValidationError("Selecciona un elemento y un destino válidos.")
        if kind == "relacionar":
            expected = next(pair["right_id"] for pair in item["solution_pairs"] if pair["left_id"] == element_id)
        else:
            expected = next(pair["category_id"] for pair in item["solution_categories"] if pair["element_id"] == element_id)
        correct = selection == expected
        unit_key = f"{item_id}:{element_id}"
    elif kind == "elegir":
        if element_id is not None or not isinstance(selection, str) or selection not in {option["id"] for option in item["options"]}:
            raise ValidationError("Selecciona una respuesta disponible.")
        correct, unit_key = selection == item["correct_option_id"], item_id
    else:
        identifiers = {element["id"] for element in item["elements"]}
        if (element_id is not None or type(selection) is not list or not all(isinstance(value, str) for value in selection)
                or len(selection) != len(identifiers) or set(selection) != identifiers):
            raise ValidationError("La secuencia debe incluir todos los elementos una sola vez.")
        correct, unit_key = selection == item["correct_order"], item_id
    # La selección se usa solo aquí; no se devuelve ni se persiste.
    return {"unit_key": unit_key, "is_correct": correct,
            "feedback": item["feedback_correct"] if correct else item["feedback_incorrect"]}
