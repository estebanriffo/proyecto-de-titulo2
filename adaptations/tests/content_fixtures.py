"""Actividades educativas ficticias; no contienen identidades ni datos de estudiantes."""

from copy import deepcopy

from adaptations.schemas import SUPPORT_KEYS


def activity_content(activity_type="clasificar", **overrides):
    item = {
        "id": "ejercicio_1", "prompt": "Observa los elementos y sigue la instrucción.",
        "hints": ["Busca qué tienen en común."],
        "feedback_correct": "Bien, reconociste la relación.",
        "feedback_incorrect": "Observa el ejemplo y vuelve a intentarlo.",
    }
    animal = {"id": "oveja", "label": "Oveja"}
    fruit = {"id": "manzana", "label": "Manzana"}
    categories = [{"id": "animales", "label": "Animales"}, {"id": "frutas", "label": "Frutas"}]
    if activity_type == "relacionar":
        item.update(left=[animal, fruit], right=categories, solution_pairs=[
            {"left_id": "oveja", "right_id": "animales"},
            {"left_id": "manzana", "right_id": "frutas"},
        ])
    elif activity_type == "clasificar":
        item.update(elements=[animal, fruit], categories=categories, solution_categories=[
            {"element_id": "oveja", "category_id": "animales"},
            {"element_id": "manzana", "category_id": "frutas"},
        ])
    elif activity_type == "elegir":
        item.update(options=categories, correct_option_id="animales")
    elif activity_type == "ordenar":
        item.update(elements=[{"id": f"paso_{index}", "label": label} for index, label in enumerate(
            ["Preparar la tierra", "Sembrar", "Regar"], start=1,
        )], correct_order=["paso_1", "paso_2", "paso_3"])
    else:
        raise ValueError("Tipo de actividad ficticia desconocido")
    content = {
        "schema_version": 1, "activity_type": activity_type, "title": "Animales",
        "description": "Actividad ficticia para probar el contrato de contenido.",
        "learning_objective": "Reconocer la categoría de los animales.",
        "instructions": "Lee la consigna y responde a tu ritmo.",
        "worked_example": "Una vaca pertenece al grupo de los animales.",
        "supports": dict.fromkeys(SUPPORT_KEYS, False), "items": [item],
    }
    content.update(overrides)
    return deepcopy(content)
