"""Edición autorizada de una revisión de borrador, sin modificar su fuente."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404

from adaptations.access import visible_adaptations, visible_sources
from adaptations.models import ActivityAdaptation
from adaptations.schemas import validate_activity_content
from .generation import _user


def save_draft(*, user, adaptation_id, revision, content, educational_level):
    user = _user(user.pk)
    if type(revision) is not int or revision < 1:
        raise ValidationError("Indica la revisión del borrador.", code="invalid_revision")
    if not isinstance(educational_level, str) or not educational_level.strip() or len(educational_level.strip()) > 120:
        raise ValidationError("Indica un nivel educativo de hasta 120 caracteres.", code="invalid_level")
    with transaction.atomic():
        draft = get_object_or_404(visible_adaptations(user).select_for_update(), pk=adaptation_id)
        if not visible_sources(user).filter(pk=draft.source_id).exists():
            raise PermissionDenied
        if draft.status != ActivityAdaptation.Status.DRAFT:
            raise ValidationError("Solo se pueden editar borradores. La publicación es inmutable.", code="not_editable")
        if draft.revision != revision:
            raise ValidationError("El borrador cambió en otra sesión. Tus cambios no se guardaron. Abre la versión actual en otra pestaña y compárala antes de volver a editar.", code="revision_conflict")
        normalized = validate_activity_content(content, activity_type=draft.activity_type)
        draft.content = normalized
        draft.learning_objective = normalized["learning_objective"]
        draft.supports = normalized["supports"]
        draft.educational_level = educational_level.strip()
        draft.save()
        return draft
