"""Contrato privado aprendo.activity.v1; compartido por importación, IA y edición."""

import html
import json
import re
import unicodedata
from typing import Annotated, Literal, Union

from django.core.exceptions import ValidationError
from pydantic import (
    BaseModel, BeforeValidator, ConfigDict, Field, TypeAdapter,
    ValidationError as SchemaValidationError, field_validator, model_validator,
)

MAX_CONTENT_BYTES = 256 * 1024
SUPPORT_KEYS = (
    "brief_instructions", "worked_examples", "graded_hints", "one_task_per_screen",
    "unlimited_retries", "optional_read_aloud",
)
_HTML = re.compile(r"<(?:/?[a-zA-Z][^<>]*|![^<>]*|\?[^<>]*)>")
_PATH = re.compile(
    r"(?:\b(?:https?|file|javascript|data):|\b[a-zA-Z]:[\\/]|\\\\"
    r"|(?<!\w)(?:\.{1,2}[\\/]|/[a-zA-Z._~])"
    r"|\b(?:[\w.-]+[\\/])+[\w.-]+\.[a-zA-Z][a-zA-Z0-9]{0,9}\b)",
    re.IGNORECASE,
)


def _plain_text(value):
    if not isinstance(value, str):
        return value  # strict=True rechaza tipos distintos de texto sin convertirlos.
    value = unicodedata.normalize("NFC", value).replace("\r\n", "\n").replace("\r", "\n").strip()
    decoded = value
    # No se interpreta HTML; se reconoce también su representación con entidades.
    for _ in range(8):
        unescaped = html.unescape(decoded)
        if unescaped == decoded:
            break
        decoded = unescaped
    if _HTML.search(decoded) or _PATH.search(decoded):
        raise ValueError("Usa texto plano sin etiquetas HTML, enlaces ni rutas de archivos.")
    if any((ord(character) < 32 and character not in "\n\t") or ord(character) == 127 for character in value):
        raise ValueError("El texto contiene caracteres de control no admitidos.")
    return value


def _text(limit, *, empty=False):
    return Annotated[str, BeforeValidator(_plain_text), Field(min_length=0 if empty else 1, max_length=limit)]


LocalId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,39}$", min_length=1, max_length=40)]
Label = _text(120)
Instruction = _text(600)
Hint = _text(200)
Objective = _text(1000)


class ContentModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class Supports(ContentModel):
    brief_instructions: bool
    worked_examples: bool
    graded_hints: bool
    one_task_per_screen: bool
    unlimited_retries: bool
    optional_read_aloud: bool


class Element(ContentModel):
    id: LocalId
    label: Label


def _unique_ids(elements):
    identifiers = [element.id for element in elements]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Los identificadores deben ser únicos dentro de cada colección.")
    return set(identifiers)


class BaseItem(ContentModel):
    id: LocalId
    prompt: Instruction
    hints: Annotated[list[Hint], Field(max_length=3)]
    feedback_correct: Instruction
    feedback_incorrect: Instruction


class MatchPair(ContentModel):
    left_id: LocalId
    right_id: LocalId


class MatchItem(BaseItem):
    left: Annotated[list[Element], Field(min_length=2, max_length=6)]
    right: Annotated[list[Element], Field(min_length=2, max_length=6)]
    solution_pairs: Annotated[list[MatchPair], Field(min_length=2, max_length=6)]

    @model_validator(mode="after")
    def complete_bijection(self):
        left, right = _unique_ids(self.left), _unique_ids(self.right)
        if (len(self.left) != len(self.right) or len(self.solution_pairs) != len(self.left)
                or {pair.left_id for pair in self.solution_pairs} != left
                or {pair.right_id for pair in self.solution_pairs} != right):
            raise ValueError("La solución debe relacionar todos los elementos una sola vez por lado.")
        return self


class CategoryAssignment(ContentModel):
    element_id: LocalId
    category_id: LocalId


class ClassifyItem(BaseItem):
    elements: Annotated[list[Element], Field(min_length=1, max_length=12)]
    categories: Annotated[list[Element], Field(min_length=2, max_length=4)]
    solution_categories: Annotated[list[CategoryAssignment], Field(min_length=1, max_length=12)]

    @model_validator(mode="after")
    def complete_classification(self):
        elements, categories = _unique_ids(self.elements), _unique_ids(self.categories)
        if (len(self.solution_categories) != len(self.elements)
                or {assignment.element_id for assignment in self.solution_categories} != elements
                or any(assignment.category_id not in categories for assignment in self.solution_categories)):
            raise ValueError("Asigna cada elemento una sola vez a una categoría existente.")
        return self


class ChooseItem(BaseItem):
    options: Annotated[list[Element], Field(min_length=2, max_length=4)]
    correct_option_id: LocalId

    @model_validator(mode="after")
    def distinct_options_and_one_answer(self):
        options = _unique_ids(self.options)
        labels = {" ".join(option.label.split()).casefold() for option in self.options}
        if len(labels) != len(self.options):
            raise ValueError("Las opciones deben tener textos diferentes.")
        if self.correct_option_id not in options:
            raise ValueError("La respuesta correcta debe identificar una opción existente.")
        return self


class OrderItem(BaseItem):
    elements: Annotated[list[Element], Field(min_length=3, max_length=6)]
    correct_order: Annotated[list[LocalId], Field(min_length=3, max_length=6)]

    @model_validator(mode="after")
    def complete_permutation(self):
        elements = _unique_ids(self.elements)
        if len(self.correct_order) != len(self.elements) or set(self.correct_order) != elements:
            raise ValueError("El orden correcto debe incluir todos los elementos sin repeticiones.")
        return self


class BaseActivity(ContentModel):
    schema_version: Literal[1]
    title: _text(100)
    description: _text(300, empty=True)
    learning_objective: Objective
    instructions: Instruction
    worked_example: _text(600, empty=True)
    supports: Supports

    @field_validator("schema_version", mode="before")
    @classmethod
    def integer_version(cls, value):
        if type(value) is not int:
            raise ValueError("La versión del esquema debe ser el entero 1.")
        return value

    @model_validator(mode="after")
    def common_rules(self):
        _unique_ids(self.items)
        if self.supports.worked_examples and not self.worked_example:
            raise ValueError("Incluye un ejemplo cuando ese apoyo está activado.")
        if self.supports.graded_hints and any(not item.hints for item in self.items):
            raise ValueError("Incluye al menos una pista por ítem cuando ese apoyo está activado.")
        return self


class MatchActivity(BaseActivity):
    activity_type: Literal["relacionar"]
    items: Annotated[list[MatchItem], Field(min_length=1, max_length=20)]


class ClassifyActivity(BaseActivity):
    activity_type: Literal["clasificar"]
    items: Annotated[list[ClassifyItem], Field(min_length=1, max_length=20)]


class ChooseActivity(BaseActivity):
    activity_type: Literal["elegir"]
    items: Annotated[list[ChooseItem], Field(min_length=1, max_length=20)]


class OrderActivity(BaseActivity):
    activity_type: Literal["ordenar"]
    items: Annotated[list[OrderItem], Field(min_length=1, max_length=20)]


ACTIVITY_MODELS = {
    "relacionar": MatchActivity, "clasificar": ClassifyActivity,
    "elegir": ChooseActivity, "ordenar": OrderActivity,
}
_CONTENT = TypeAdapter(Annotated[
    Union[MatchActivity, ClassifyActivity, ChooseActivity, OrderActivity],
    Field(discriminator="activity_type"),
])
_OBJECTIVE = TypeAdapter(Objective, config=ConfigDict(strict=True))
_KNOWN_LOCATIONS = frozenset(ACTIVITY_MODELS) | {
    name for model in (
        BaseActivity, Supports, Element, BaseItem, MatchPair, MatchItem, CategoryAssignment,
        ClassifyItem, ChooseItem, OrderItem,
    ) for name in model.model_fields
} | {"items", "activity_type", "visual", "worked_example_visual", "visual_assets", "tokens", "sequence", "image",
    "kind", "count", "shape", "layout", "rows", "columns", "positions", "row", "column", "fill", "frames",
    "resource_key", "sha256", "width", "height", "mime_type"}


def _safe_location(parts):
    safe=[str(part) if (isinstance(part,int) and 0<=part<=9999) or part in _KNOWN_LOCATIONS else "campo" for part in parts[:8]]
    location=".".join(safe) or "contenido"
    return location if len(location)<=160 else ".".join(safe[:4])


def _schema_error(error):
    messages = []
    for detail in error.errors(include_input=False, include_context=False, include_url=False):
        # Nunca incluir valores, soluciones ni claves arbitrarias del documento en el error.
        location = _safe_location(detail["loc"])
        reason = {
            "missing": "Falta un campo obligatorio.",
            "extra_forbidden": "Este campo no está permitido.",
        }.get(detail["type"], "El valor no cumple el tipo, límite o relación exigidos.")
        if detail["type"] == "value_error":
            reason = detail["msg"].removeprefix("Value error, ")
        elif "count" in detail["loc"]:
            reason="La cantidad debe ser un entero entre 0 y 64. En fila, hasta 16 fichas."
        elif any(part in detail["loc"] for part in ("rows","columns")):
            reason="La cuadrícula admite entre 1 y 16 filas y columnas."
        elif "frames" in detail["loc"] and detail["type"] in {"too_long","too_short"}:
            reason="La secuencia debe tener entre 2 y 6 etapas."
        messages.append(f"{location}: {reason}")
    result = ValidationError(messages, code="invalid_activity_content")
    permitted_codes = {"missing", "extra_forbidden", "value_error", "string_too_long", "string_too_short", "too_long", "too_short", "literal_error", "string_pattern_mismatch", "bool_type", "string_type", "list_type", "dict_type", "union_tag_invalid", "union_tag_not_found"}
    result.diagnostics = [{"code": detail["type"] if detail["type"] in permitted_codes else "invalid_value",
        "path": _safe_location(detail["loc"])}
        for detail in error.errors(include_input=False, include_context=False, include_url=False)[:8]]
    return result


def validate_diagnostics(value):
    codes = {"missing", "extra_forbidden", "value_error", "string_too_long", "string_too_short", "too_long", "too_short", "literal_error", "string_pattern_mismatch", "bool_type", "string_type", "list_type", "dict_type", "union_tag_invalid", "union_tag_not_found", "invalid_value", "invalid_json", "configuration_mismatch"}
    if not isinstance(value, list) or len(value) > 8:
        raise ValidationError("El diagnóstico debe ser una lista acotada de códigos y rutas permitidos.")
    for item in value:
        if (not isinstance(item, dict) or set(item) != {"code", "path"} or item["code"] not in codes
                or not isinstance(item["path"], str) or not 1 <= len(item["path"]) <= 160
                or any(part not in _KNOWN_LOCATIONS and part not in {"campo", "contenido"}
                       and not (part.isascii() and part.isdigit() and len(part) <= 4) for part in item["path"].split("."))):
            raise ValidationError("El diagnóstico contiene códigos o rutas no permitidos.")
    return value


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Clave JSON duplicada")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("Constante JSON no admitida")


def _bounded_object(value):
    try:
        if isinstance(value, (str, bytes)):
            encoded = value.encode("utf-8") if isinstance(value, str) else value
            if len(encoded) > MAX_CONTENT_BYTES:
                raise ValueError
            # Se exige UTF-8; no se admiten constantes no finitas ni claves repetidas.
            value = json.loads(encoded.decode("utf-8"), object_pairs_hook=_unique_object,
                               parse_constant=_reject_constant)
        if not isinstance(value, dict):
            raise ValueError
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        if len(encoded) > MAX_CONTENT_BYTES:
            raise ValueError
    except (TypeError, ValueError, RecursionError):
        error = ValidationError(
            "Usa un objeto JSON UTF-8 válido de hasta 256 KiB, sin claves duplicadas.",
            code="invalid_activity_content",
        )
        error.diagnostics = [{"code": "invalid_json", "path": "contenido"}]
        raise error from None
    return value


def validate_activity_content(value, *, activity_type=None, learning_objective=None, supports=None):
    """Devuelve una copia normalizada. Los parámetros fijan la decisión docente."""
    value = _bounded_object(value)
    try:
        if type(value.get("schema_version")) is int and value["schema_version"] == 2:
            from .visual_schemas import CONTENT
            activity = CONTENT.validate_python(value)
        else:
            activity = _CONTENT.validate_python(value)
        if learning_objective is not None:
            learning_objective = _OBJECTIVE.validate_python(learning_objective)
        if supports is not None:
            supports = Supports.model_validate(supports).model_dump()
    except SchemaValidationError as error:
        raise _schema_error(error) from None
    if ((activity_type is not None and activity.activity_type != activity_type)
            or (learning_objective is not None and activity.learning_objective != learning_objective)
            or (supports is not None and activity.supports.model_dump() != supports)):
        error = ValidationError(
            "La propuesta debe conservar el tipo, el objetivo y los apoyos seleccionados por el docente.",
            code="adaptation_configuration_mismatch",
        )
        error.diagnostics = [{"code": "configuration_mismatch", "path": name}
            for name, expected, actual in (("activity_type", activity_type, activity.activity_type),
                ("learning_objective", learning_objective, activity.learning_objective),
                ("supports", supports, activity.supports.model_dump())) if expected is not None and expected != actual]
        raise error
    normalized = activity.model_dump(mode="json")
    _bounded_object(normalized)
    return normalized


def activity_json_schema(activity_type, *, version=1):
    """Esquema de la variante seleccionada para salida estructurada; sin llamadas de IA.

    Las referencias entre elementos, la unicidad y las decisiones del docente se
    comprueban siempre con validate_activity_content, también al usar este esquema.
    """
    if not isinstance(activity_type, str) or activity_type not in ACTIVITY_MODELS:
        raise ValidationError("Selecciona un tipo de actividad válido.", code="invalid_activity_type")
    if version == 2:
        from .visual_schemas import MODELS
        return MODELS[activity_type].model_json_schema()
    return ACTIVITY_MODELS[activity_type].model_json_schema()
