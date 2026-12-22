"""Preparación versionada y publicación de exportaciones controladas."""
import hashlib
import shutil
import tempfile
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError, PermissionDenied
from django.core.files.base import ContentFile
from django.db import connections, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from activities.models import Activity
from activities.assignments import assignment_gate
from courses.services import publication_courses, install_course_assignments
from adaptations.access import visible_adaptations, visible_sources
from adaptations.models import ActivityAdaptation, REVIEW_KEYS, review_keys
from adaptations.storage import PrivateSourceStorage
from learning.access import can_record_results
from .generation import _user
from .godot import template_record, trusted_file


def _durable_boundary():
    connection = connections["default"]
    if not connection.get_autocommit() and not all(getattr(block, "_from_testcase", False) for block in connection.atomic_blocks):
        raise RuntimeError("Preparar o publicar archivos requiere una transacción propia duradera.")


def _locked(user, adaptation_id, revision):
    user = _user(user.pk)
    draft = get_object_or_404(visible_adaptations(user).select_for_update(), pk=adaptation_id)
    if not visible_sources(user).filter(pk=draft.source_id).exists():
        raise PermissionDenied
    if type(revision) is not int or draft.revision != revision:
        raise ValidationError("La propuesta cambió. Revisa la versión actual antes de publicar.", code="revision_conflict")
    return draft


def _students(identifiers, *, allow_empty=False):
    from django.contrib.auth import get_user_model
    users = list(get_user_model().objects.filter(pk__in=identifiers).order_by("pk"))
    if (not users and not allow_empty) or len(users) != len(set(identifiers)) or any(not can_record_results(user) for user in users):
        raise ValidationError("Selecciona estudiantes habilitados, con correo verificado y sin roles incompatibles.")
    return users


def _remove_tree(path):
    base = Path(settings.GODOT_ACTIVITIES_ROOT).resolve()
    path = Path(path).resolve()
    if path == base or not path.is_relative_to(base):
        raise RuntimeError("Ruta de limpieza fuera del almacenamiento de actividades.")
    if path.exists():
        shutil.rmtree(path)


def prepare_publication(*, user, adaptation_id, revision, student_ids, cover=None, course_ids=()):
    """cover procede de la validación y recodificación de ActivityUploadForm."""
    _durable_boundary()
    storage, new_name = PrivateSourceStorage(), None
    try:
        with transaction.atomic(durable=True):
            assignment_gate(write=True)
            draft = _locked(user, adaptation_id, revision)
            if draft.status != "draft":
                raise ValidationError("Solo se preparan borradores.", code="not_editable")
            courses = publication_courses(owner_id=draft.owner_id, course_ids=course_ids)
            students = _students(student_ids, allow_empty=bool(courses))
            record, _ = template_record(draft.activity_type, draft.template_version)
            previous = draft.publication_settings
            config = {"student_ids": sorted(student.pk for student in students)}
            if courses:
                config.update(course_ids=sorted(str(c.pk) for c in courses), course_revisions={str(c.pk): c.revision for c in courses})
            if cover is not None:
                from activities.forms import ActivityUploadForm
                validator = ActivityUploadForm()
                validator.cleaned_data = {"image": cover}
                cover = validator.clean_image()
                cover.seek(0)
                data = cover.read()
                digest = hashlib.sha256(data).hexdigest()
                matches = False
                if digest == previous.get("cover_sha256") and storage.exists(previous["cover_name"]):
                    with storage.open(previous["cover_name"], "rb") as saved:
                        matches = hashlib.sha256(saved.read()).hexdigest() == digest
                if matches:
                    config.update(cover_name=previous["cover_name"], cover_sha256=digest)
                else:
                    new_name = f"covers/{draft.pk}/{uuid4().hex}/cover.png"
                    storage.save(new_name, ContentFile(data, name="cover.png"))
                    config.update(cover_name=new_name, cover_sha256=digest)
            elif previous:
                config.update(cover_name=previous["cover_name"], cover_sha256=previous["cover_sha256"])
            else:
                raise ValidationError("Selecciona una portada para la copia.")
            if not draft.activity_id:
                draft.activity = Activity.objects.create(owner=draft.owner, title=draft.content["title"],
                    description=draft.content["description"], entrypoint=record["entrypoint"])
            draft.publication_settings = config
            draft.save()
            if previous and previous["cover_name"] != config["cover_name"]:
                transaction.on_commit(lambda name=previous["cover_name"]: storage.delete(name), robust=True)
        return draft
    except Exception:
        if new_name:
            storage.delete(new_name)
        raise


def publish_adaptation(*, user, adaptation_id, revision, checks):
    _durable_boundary()
    destination, installed = None, False
    try:
        with transaction.atomic(durable=True):
            assignment_gate(write=True)
            draft = _locked(user, adaptation_id, revision)
            if draft.status == "published":
                return draft.activity  # Reenvío de la misma revisión, sin otra copia.
            if draft.status != "draft" or not draft.activity_id or not draft.publication_settings:
                raise ValidationError("Prepara la portada y los destinatarios antes de revisar.")
            if set(checks) != set(review_keys(draft.content)) or any(value is not True for value in checks.values()):
                raise ValidationError("Confirma claridad, pertinencia, distractores y apoyos de esta revisión.")
            courses = publication_courses(owner_id=draft.owner_id, course_ids=draft.publication_settings.get("course_ids", []),
                revisions=draft.publication_settings.get("course_revisions", {}))
            students = _students(draft.publication_settings["student_ids"], allow_empty=bool(courses))
            if draft.content.get("schema_version")==2:
                visual_record,_=template_record(draft.activity_type,draft.template_version)
                if visual_record.get("visual_protocol")!=1:raise ValidationError("Esta actividad necesita una plantilla visual compatible.")
                from .visual_assets import verify_attachments
                verify_attachments(draft)
            storage = PrivateSourceStorage()
            with storage.open(draft.publication_settings["cover_name"], "rb") as source:
                image = source.read()
            if hashlib.sha256(image).hexdigest() != draft.publication_settings["cover_sha256"]:
                raise ValidationError("La portada cambió. Prepárala de nuevo antes de publicar.")
            record, _ = template_record(draft.activity_type, draft.template_version)
            activity = Activity.objects.select_for_update().get(pk=draft.activity_id, is_active=False)
            base = Path(settings.GODOT_ACTIVITIES_ROOT).resolve()
            base.mkdir(parents=True, exist_ok=True)
            destination = base / str(activity.pk)
            if destination.exists():
                raise ValidationError("La copia ya tiene archivos. Requiere revisar su estado antes de publicar.")
            with tempfile.TemporaryDirectory(dir=base, prefix="adaptation-") as temporary:
                package = Path(temporary) / "package"
                package.mkdir()
                for filename in record["files"]:
                    target = package / filename
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(trusted_file(draft.activity_type, draft.template_version, filename), target)
                (Path(temporary) / "cover.png").write_bytes(image)
                activity.title, activity.description = draft.content["title"], draft.content["description"]
                activity.students.set(students)
                draft.reviewed_revision, draft.reviewer, draft.reviewed_at = draft.revision, _user(user.pk), timezone.now()
                draft.review_checks = checks
                draft.save()
                draft.status = "published"
                draft.save()
                activity.is_active = True
                activity.save()
                install_course_assignments(activity, courses)
                Path(temporary).rename(destination)
                installed = True
        return activity
    except Exception:
        if installed:
            _remove_tree(destination)
        raise
