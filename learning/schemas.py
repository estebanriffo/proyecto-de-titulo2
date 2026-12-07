"""Contrato narrativo limitado y referencias locales a evidencia autorizada."""
import json
import re
from typing import Annotated, Literal

from django.core.exceptions import ValidationError
from pydantic import Field, ValidationError as PydanticError
from adaptations.schemas import ContentModel, _text, _bounded_object

Reference = Annotated[str, Field(pattern=r"^r(?:[1-9]|1[0-9]|20)$")]
CODE_PATTERN = re.compile(r"```|\b(?:__import__|eval|exec)\s*\(|\b(?:import|from)\s+[a-zA-Z_][\w.]*|\bos\.system\s*\(|\bsubprocess\.")


class EvidenceStatement(ContentModel):
    text: _text(600)
    evidence_refs: Annotated[list[Reference], Field(min_length=1, max_length=20)]


class LearningNarrative(ContentModel):
    schema_version: Literal["aprendo.learning-analysis.v1"]
    summary: _text(1500)
    observations: Annotated[list[EvidenceStatement], Field(max_length=10)]
    strengths: Annotated[list[EvidenceStatement], Field(max_length=10)]
    observed_difficulties: Annotated[list[EvidenceStatement], Field(max_length=10)]
    suggestions: Annotated[list[EvidenceStatement], Field(max_length=5)]
    limitations: Annotated[list[_text(600)], Field(min_length=1, max_length=10)]


def validate_analysis_content(value, evidence_refs):
    try:
        value = _bounded_object(value)
        if len(json.dumps(value, ensure_ascii=False).encode("utf-8")) > 64 * 1024:
            raise ValueError
        result = LearningNarrative.model_validate(value).model_dump(mode="json")
        for name in ("observations", "strengths", "observed_difficulties", "suggestions"):
            for statement in result[name]:
                refs = statement["evidence_refs"]
                if not set(refs) <= set(evidence_refs) or len(set(refs)) != len(refs):
                    raise ValueError
        encoded = json.dumps(result, ensure_ascii=False)
        if CODE_PATTERN.search(encoded):
            raise ValueError
        if re.search(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|\b[0-9a-fA-F]{8}-[0-9a-fA-F-]{27,}\b", encoded):
            raise ValueError
        return result
    except (PydanticError, ValueError, TypeError, ValidationError):
        raise ValidationError("El informe no cumple el esquema narrativo o contiene referencias o identificadores no permitidos.", code="invalid_analysis_content") from None


def analysis_json_schema():
    return LearningNarrative.model_json_schema()
