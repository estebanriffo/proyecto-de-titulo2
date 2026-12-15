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
        from .visual_assets import resolve_content_assets,sync_attachments,verify_attachments
        content,assets=resolve_content_assets(draft,content)
        normalized = validate_activity_content(content, activity_type=draft.activity_type)
        if normalized.get("schema_version")==2:
            sync_attachments(draft,assets)
            verify_attachments(draft,content=normalized)
            from .godot import template_record,visual_template_version
            version=visual_template_version();template_record(draft.activity_type,version)
            draft.template_version=version
        elif draft.prompt_version=="adaptation-v6":
            from .godot import generation_template_version,template_record
            version=generation_template_version()
            template_record(draft.activity_type,version)
            draft.template_version=version
        draft.content = normalized
        draft.learning_objective = normalized["learning_objective"]
        draft.supports = normalized["supports"]
        draft.educational_level = educational_level.strip()
        draft.save()
        return draft


def create_visual_version(*,user,adaptation_id,request_key):
    from copy import deepcopy
    from uuid import UUID
    from adaptations.models import AdaptationVisualAttachment
    from .godot import template_record,visual_template_version
    user=_user(user.pk);key=UUID(str(request_key))
    with transaction.atomic():
        original=get_object_or_404(visible_adaptations(user).select_for_update(),pk=adaptation_id,status__in=["draft","published"])
        if not visible_sources(user).filter(pk=original.source_id).exists():raise PermissionDenied
        previous=ActivityAdaptation.objects.filter(request_key=key).first()
        if previous:
            if previous.owner_id!=user.pk or previous.parent_id!=original.pk:raise ValidationError("La clave identifica otra copia.")
            return previous
        version=visual_template_version();template_record(original.activity_type,version)
        content=deepcopy(original.content);content.update(schema_version=2)
        content=validate_activity_content(content)
        draft=ActivityAdaptation.objects.create(owner=user,source=original.source,parent=original,request_key=key,
            activity_type=original.activity_type,learning_objective=original.learning_objective,
            educational_level=original.educational_level,supports=original.supports,status="draft",content=content,
            input_snapshot={**deepcopy(original.input_snapshot),"visual_version_of":str(original.pk)},
            template_version=version,prompt_version="manual-visual-v1")
        for attachment in original.visual_attachments.filter(resource_key__in=content.get("visual_assets",{})):
            AdaptationVisualAttachment.objects.create(adaptation=draft,asset=attachment.asset,
                resource_key=attachment.resource_key,sha256=attachment.sha256)
        return draft
