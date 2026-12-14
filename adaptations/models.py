import hashlib
import json
import logging
import re
from copy import deepcopy
from uuid import uuid4

from django.conf import settings
from allauth.account.models import EmailAddress
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import connections, models, router, transaction

from accounts.access import can_manage_accounts
from activities.access import can_publish, visible_activities

from .fields import OriginalSourceFileField, RepresentationFileField
from .schemas import SUPPORT_KEYS, validate_activity_content
from .storage import PrivateSourceStorage, source_upload_path, representation_upload_path, visual_upload_path

logger = logging.getLogger(__name__)

REVIEW_KEYS = ("clarity", "suitability", "distractions", "supports")


def review_keys(content):
    return REVIEW_KEYS + (("visual_fidelity", "visual_accessibility") if content.get("schema_version") == 2 else ())


def default_supports():
    return dict.fromkeys(SUPPORT_KEYS, False)


class AdaptationSource(models.Model):
    class Kind(models.TextChoices):
        DOCX = "docx", "Documento Word"
        GODOT_ZIP = "godot_zip", "Paquete de Godot"

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="adaptation_sources",
        verbose_name="propietario",
    )
    kind = models.CharField("tipo", max_length=16, choices=Kind.choices)
    original_file = OriginalSourceFileField(
        "archivo original", storage=PrivateSourceStorage(), upload_to=source_upload_path,
        max_length=255,
    )
    sha256 = models.CharField("resumen SHA-256", max_length=64, editable=False)
    source_activity = models.ForeignKey(
        "activities.Activity", on_delete=models.PROTECT, null=True, blank=True,
        related_name="adaptation_sources", verbose_name="actividad de origen",
    )
    normalized_content = models.JSONField("contenido normalizado", default=dict, blank=True)
    created_at = models.DateTimeField("fecha de creación", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "id"]
        verbose_name = "fuente de adaptación"
        verbose_name_plural = "fuentes de adaptación"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind__in=["docx", "godot_zip"]),
                name="adaptation_source_kind_valid",
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} · {self.pk}"

    def clean(self):
        super().clean()
        errors = {}
        limits = {self.Kind.DOCX: 10 * 1024 * 1024, self.Kind.GODOT_ZIP: 150 * 1024 * 1024}
        if self.original_file and self._state.adding:
            if self.original_file._committed:
                errors["original_file"] = "Adjunta un archivo nuevo, no una ruta almacenada."
            elif self.kind in limits and not 0 < self.original_file.size <= limits[self.kind]:
                errors["original_file"] = "El archivo está vacío o supera el límite de su tipo."
        try:
            encoded = json.dumps(self.normalized_content, ensure_ascii=False, allow_nan=False)
            if not isinstance(self.normalized_content, dict) or len(encoded.encode("utf-8")) > 256 * 1024:
                errors["normalized_content"] = "Usa un objeto JSON de hasta 256 KiB."
        except (TypeError, ValueError):
            errors["normalized_content"] = "El contenido normalizado debe ser un objeto JSON válido."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not self._state.adding or kwargs.get("force_update") or kwargs.get("update_fields") is not None:
            raise ValidationError("Las fuentes originales son inmutables. Crea una fuente nueva.")
        database = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        connection = connections[database]
        if not connection.get_autocommit() and not connection.in_atomic_block:
            raise RuntimeError("La creación de fuentes requiere una transacción propia con autocommit.")
        self.full_clean(exclude=["sha256"])
        if self.source_activity_id:
            if not visible_activities(self.owner).filter(pk=self.source_activity_id).exists():
                raise ValidationError({
                    "source_activity": "La actividad de origen no está autorizada para este propietario.",
                })
        digest = hashlib.sha256()
        limit = 10 * 1024 * 1024 if self.kind == self.Kind.DOCX else 150 * 1024 * 1024
        size = 0
        for chunk in self.original_file.chunks():
            size += len(chunk)
            if size > limit:
                raise ValidationError({"original_file": "El archivo supera el límite de su tipo."})
            digest.update(chunk)
        if not size:
            raise ValidationError({"original_file": "El archivo está vacío."})
        self.original_file.seek(0)
        self.sha256 = digest.hexdigest()
        kwargs["force_insert"] = True
        try:
            with transaction.atomic(using=database, durable=True):
                self._writing_original = True
                try:
                    return super().save(*args, **kwargs)
                finally:
                    self._writing_original = False
        except Exception:
            if self.original_file._committed:
                try:
                    self.original_file.close()
                    self.original_file.storage.delete(self.original_file.name)
                except OSError:
                    logger.warning("No se pudo limpiar el archivo de una fuente fallida: %s", self.pk)
            raise


class AdaptationSourceRepresentation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    source = models.ForeignKey(AdaptationSource, on_delete=models.CASCADE, related_name="representations")
    kind = models.CharField(max_length=8, default="pdf", editable=False)
    converter_version = models.CharField(max_length=255)
    source_sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=16, default="pending", choices=[
        ("pending", "Pendiente"), ("processing", "Preparando"), ("ready", "Listo"), ("error", "Error")])
    file = RepresentationFileField(storage=PrivateSourceStorage(), upload_to=representation_upload_path,
                                   max_length=255, blank=True)
    sha256 = models.CharField(max_length=64, blank=True)
    size = models.PositiveIntegerField(default=0)
    pages = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    reservation_key = models.UUIDField(null=True, blank=True)
    error_code = models.CharField(max_length=64, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source", "source_sha256", "converter_version"], name="source_representation_unique"),
            models.CheckConstraint(condition=models.Q(kind="pdf", status__in=["pending", "processing", "ready", "error"]), name="source_representation_state_valid"),
            models.CheckConstraint(condition=~models.Q(status="ready") | (models.Q(size__gt=0, size__lte=10485760, pages__gt=0, pages__lte=20) & ~models.Q(file="") & ~models.Q(sha256="")), name="source_representation_ready_valid"),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Las representaciones se actualizan solo desde el preparador.")
        if self.status != "pending" or self.file or self.source_sha256 != self.source.sha256 or self.source.kind != "docx":
            raise ValidationError("La representación debe comenzar pendiente y corresponder a un Word original.")
        return super().save(*args, **kwargs)


class ActivityAdaptation(models.Model):
    class ActivityType(models.TextChoices):
        MATCH = "relacionar", "Relacionar"
        CLASSIFY = "clasificar", "Clasificar"
        CHOOSE = "elegir", "Elegir una respuesta"
        ORDER = "ordenar", "Ordenar secuencias"

    class Status(models.TextChoices):
        GENERATING = "generating", "Generando"
        DRAFT = "draft", "Borrador"
        ERROR = "error", "Error"
        PUBLISHED = "published", "Publicada"

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="activity_adaptations",
    )
    source = models.ForeignKey(AdaptationSource, on_delete=models.PROTECT, related_name="adaptations")
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True, related_name="derived_adaptations",
    )
    activity = models.OneToOneField(
        "activities.Activity", on_delete=models.PROTECT, null=True, blank=True,
        related_name="adaptation",
    )
    activity_type = models.CharField("tipo de actividad", max_length=16, choices=ActivityType.choices)
    learning_objective = models.CharField("objetivo de aprendizaje", max_length=1000)
    educational_level = models.CharField("nivel educativo", max_length=120)
    supports = models.JSONField("apoyos", default=default_supports)
    input_snapshot = models.JSONField("contenido fuente revisado", default=dict, blank=True)
    content = models.JSONField("propuesta privada", default=dict, blank=True)
    publication_settings = models.JSONField("portada y destinatarios revisables", default=dict, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.GENERATING)
    revision = models.PositiveIntegerField(default=1, editable=False)
    request_key = models.UUIDField(default=uuid4, unique=True, editable=False)
    template_version = models.CharField(max_length=120, blank=True)
    model_id = models.CharField(max_length=120, blank=True)
    prompt_version = models.CharField(max_length=120, blank=True)
    reviewed_revision = models.PositiveIntegerField(null=True, blank=True, editable=False)
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="reviewed_adaptations",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_checks = models.JSONField(default=dict, blank=True)
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)
    error_code = models.CharField(
        max_length=64, blank=True,
        validators=[RegexValidator(r"\A[a-z][a-z0-9_]*\Z", "Usa un código técnico breve, sin contenido del error.")],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    generation_started_at = models.DateTimeField(null=True, blank=True)
    generation_finished_at = models.DateTimeField(null=True, blank=True)

    # Todo cambio en estos datos exige revisar de nuevo la propuesta.
    CONFIGURATION_FIELDS = (
        "activity_type", "learning_objective", "educational_level", "supports",
        "input_snapshot", "content", "template_version", "activity_id",
        "publication_settings",
    )
    IDENTITY_FIELDS = ("owner_id", "source_id", "parent_id", "request_key", "created_at")
    REVIEW_FIELDS = ("reviewed_revision", "reviewer_id", "reviewed_at", "review_checks")

    class Meta:
        ordering = ["-created_at", "id"]
        verbose_name = "adaptación de actividad"
        verbose_name_plural = "adaptaciones de actividades"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(activity_type__in=["relacionar", "clasificar", "elegir", "ordenar"]),
                name="adaptation_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["generating", "draft", "error", "published"]),
                name="adaptation_status_valid",
            ),
            models.CheckConstraint(condition=models.Q(revision__gte=1), name="adaptation_revision_positive"),
            models.CheckConstraint(condition=~models.Q(parent=models.F("id")), name="adaptation_parent_not_self"),
            models.CheckConstraint(
                condition=(
                    models.Q(reviewed_revision__isnull=True, reviewer__isnull=True, reviewed_at__isnull=True)
                    | models.Q(reviewed_revision=models.F("revision"), reviewer__isnull=False, reviewed_at__isnull=False,
                               reviewed_revision__isnull=False)
                ),
                name="adaptation_review_consistent",
            ),
            models.CheckConstraint(
                condition=(~models.Q(status="published") | models.Q(
                    activity__isnull=False, reviewed_revision__isnull=False, reviewer__isnull=False,
                    reviewed_at__isnull=False,
                )),
                name="adaptation_publication_reviewed",
            ),
            models.CheckConstraint(
                condition=(models.Q(generation_finished_at__isnull=True) | models.Q(
                    generation_started_at__isnull=False,
                    generation_finished_at__gte=models.F("generation_started_at"),
                )),
                name="adaptation_generation_dates_valid",
            ),
        ]

    def __str__(self):
        return f"{self.get_activity_type_display()} · {self.pk} · r{self.revision}"

    def clean(self):
        super().clean()
        errors = {}
        config = self.publication_settings
        if not isinstance(config, dict) or (config and (set(config) != {"student_ids", "cover_name", "cover_sha256"}
                or not isinstance(config["student_ids"], list) or not config["student_ids"]
                or any(type(value) is not int or value <= 0 for value in config["student_ids"])
                or len(set(config["student_ids"])) != len(config["student_ids"])
                or not isinstance(config["cover_name"], str)
                or not re.fullmatch(r"covers/" + re.escape(str(self.pk)) + r"/[0-9a-f]{32}/cover\.png", config["cover_name"])
                or not isinstance(config["cover_sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", config["cover_sha256"]))):
            errors["publication_settings"] = "La portada y los destinatarios deben prepararse mediante el flujo de publicación."
        for name in ("learning_objective", "educational_level"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors[name] = "Este campo no puede estar vacío."
        if (not isinstance(self.supports, dict) or set(self.supports) != set(SUPPORT_KEYS)
                or any(type(value) is not bool for value in self.supports.values())):
            errors["supports"] = "Indica exactamente los seis apoyos con valores booleanos."
        for name in ("input_snapshot", "content"):
            try:
                value = getattr(self, name)
                encoded = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
                if not isinstance(value, dict) or len(encoded) > 256 * 1024:
                    raise ValueError
            except (TypeError, ValueError):
                errors[name] = "Usa un objeto JSON válido de hasta 256 KiB."
        if "content" not in errors and (self.content or self.status in (self.Status.DRAFT, self.Status.PUBLISHED)):
            try:
                self.content = validate_activity_content(
                    self.content, activity_type=self.activity_type,
                    learning_objective=self.learning_objective, supports=self.supports,
                )
            except ValidationError as error:
                errors["content"] = error.messages
        has_review = any(getattr(self, name) is not None for name in self.REVIEW_FIELDS[:3]) or bool(self.review_checks)
        if has_review and (
            self.reviewed_revision != self.revision or self.reviewer_id is None or self.reviewed_at is None
            or self.status not in (self.Status.DRAFT, self.Status.PUBLISHED)
            or not isinstance(self.review_checks, dict) or set(self.review_checks) != set(review_keys(self.content))
            or any(value is not True for value in self.review_checks.values())
        ):
            errors["review_checks"] = "Confirma todos los criterios para la revisión vigente del borrador."
        if self.status == self.Status.PUBLISHED and (not has_review or not self.activity_id or not self.template_version):
            errors["status"] = "Publicar requiere una copia, versión de plantilla y revisión pedagógica vigente."
        if errors:
            raise ValidationError(errors)

    def _validate_relations(self, database):
        # Se ejecuta después de full_clean: las FK ya existen y pueden consultarse.
        errors = {}
        self.owner = self._meta.get_field("owner").remote_field.model.objects.using(database).get(pk=self.owner_id)
        if not can_publish(self.owner):
            errors["owner"] = "El propietario debe conservar permiso docente o administrativo."
        administrator = can_manage_accounts(self.owner)
        if self.source.owner_id != self.owner_id and not administrator:
            errors["source"] = "La fuente no está autorizada para este propietario."
        if self.parent_id and self.parent.owner_id != self.owner_id and not administrator:
            errors["parent"] = "La adaptación de origen no está autorizada para este propietario."
        if self.activity_id:
            # Serializa el enlace de la copia con la publicación antigua.
            self.activity = self._meta.get_field("activity").remote_field.model.objects.using(database).select_for_update().get(pk=self.activity_id)
            if self.activity.owner_id != self.owner_id:
                errors["activity"] = "La copia debe pertenecer al propietario de la adaptación."
            elif self.activity_id == self.source.source_activity_id:
                errors["activity"] = "La adaptación debe conservar la actividad original y usar una copia."
            elif self.activity.is_active and self.status != self.Status.PUBLISHED:
                errors["activity"] = "Un borrador no puede vincularse a una actividad publicada."
        if self.reviewer_id:
            self.reviewer = self._meta.get_field("reviewer").remote_field.model.objects.using(database).get(pk=self.reviewer_id)
            if not can_publish(self.reviewer) or (self.reviewer_id != self.owner_id and not can_manage_accounts(self.reviewer)):
                errors["reviewer"] = "La revisión requiere un docente propietario o administrador autorizado."
        if errors:
            raise ValidationError(errors)

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        database = using or router.db_for_write(type(self), instance=self)
        if update_fields is not None:
            update_fields = frozenset(update_fields)
            if not update_fields:
                return
            allowed = {name for field in self._meta.concrete_fields for name in (field.name, field.attname)}
            if update_fields - allowed or update_fields & {"id", "revision", "created_at", "updated_at"}:
                raise ValueError("Los campos automáticos no se pueden guardar de forma parcial.")
        with transaction.atomic(using=database):
            if self._state.adding:
                if force_update or update_fields is not None or self.revision != 1 or self.status == self.Status.PUBLISHED:
                    raise ValidationError("Una adaptación nueva comienza en la revisión 1 sin publicar.")
                candidate = self
            else:
                if force_insert:
                    raise ValueError("No se puede insertar una adaptación existente.")
                previous = type(self).objects.using(database).select_for_update().get(pk=self.pk)
                if previous.status == self.Status.PUBLISHED:
                    raise ValidationError("La copia publicada es inmutable. Crea otra adaptación.", code="published_immutable")
                if self.revision != previous.revision:
                    raise ValidationError("El borrador cambió. Recárgalo antes de guardar.", code="revision_conflict")
                candidate = self
                if update_fields is not None:
                    candidate = previous
                    # Copia aparte para comparar sin alterar los datos bloqueados.
                    previous = deepcopy(previous)
                    for field in self._meta.concrete_fields:
                        if field.name in update_fields or field.attname in update_fields:
                            setattr(candidate, field.attname, deepcopy(getattr(self, field.attname)))
                if any(getattr(candidate, name) != getattr(previous, name) for name in self.IDENTITY_FIELDS):
                    raise ValidationError("No se puede cambiar el propietario, fuente, origen o clave de una adaptación.")
                if previous.activity_id and candidate.activity_id != previous.activity_id:
                    raise ValidationError({"activity": "La copia vinculada no puede sustituirse."})
                transitions = {
                    self.Status.GENERATING: {self.Status.GENERATING, self.Status.DRAFT, self.Status.ERROR},
                    self.Status.DRAFT: {self.Status.DRAFT, self.Status.PUBLISHED},
                    self.Status.ERROR: {self.Status.ERROR},
                }
                if candidate.status not in transitions[previous.status]:
                    raise ValidationError({"status": "Regenerar requiere una nueva adaptación vinculada al origen."})
                changed = any(getattr(candidate, name) != getattr(previous, name) for name in self.CONFIGURATION_FIELDS)
                if changed:
                    if previous.status == self.Status.ERROR:
                        raise ValidationError("Crea otra adaptación para corregir una generación fallida.")
                    if candidate.status == self.Status.PUBLISHED:
                        raise ValidationError("Guarda y revisa los cambios antes de publicar.")
                    candidate.revision = previous.revision + 1
                    candidate.reviewed_revision = candidate.reviewer_id = candidate.reviewed_at = None
                    candidate.review_checks = {}
            candidate.full_clean()
            candidate._validate_relations(database)
            models.Model.save(candidate, using=database, force_insert=self._state.adding, force_update=not self._state.adding)
            if candidate is not self:
                for field in self._meta.concrete_fields:
                    setattr(self, field.attname, getattr(candidate, field.attname))
                self._state.fields_cache.clear()


class ActivityPreparation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    source = models.ForeignKey(AdaptationSource, on_delete=models.PROTECT, related_name="preparations")
    adaptation = models.ForeignKey(ActivityAdaptation, on_delete=models.SET_NULL, null=True, blank=True)
    configuration = models.JSONField(default=dict, blank=True)
    selected_assets = models.JSONField(default=list, blank=True)
    stage = models.PositiveSmallIntegerField(default=1)
    revision = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(stage__gte=1, stage__lte=6, revision__gte=1), name="preparation_stage_valid"),
            models.UniqueConstraint(fields=["owner","source"],name="preparation_owner_source_unique")]


class AdaptationVisualAsset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    source = models.ForeignKey(AdaptationSource, on_delete=models.PROTECT, related_name="visual_candidates")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    origin = models.CharField(max_length=8, choices=[("docx","Word"),("upload","Carga"),("crop","Recorte")])
    parent = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True)
    provenance = models.JSONField(default=dict, blank=True)
    file = RepresentationFileField(storage=PrivateSourceStorage(), upload_to=visual_upload_path, max_length=255)
    sha256 = models.CharField(max_length=64)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    size = models.PositiveIntegerField()
    description = models.CharField(max_length=600)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(width__gte=1,width__lte=1024,height__gte=1,height__lte=1024,size__gte=1,size__lte=524288),name="visual_asset_limits")]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Los recursos visuales son inmutables. Crea otro recurso.")
        if not getattr(self,"_writing_representation",False):
            raise ValidationError("Los recursos se crean mediante el servicio de imágenes.")
        self.full_clean()
        return super().save(*args,**kwargs)


class AdaptationVisualAttachment(models.Model):
    adaptation = models.ForeignKey(ActivityAdaptation,on_delete=models.CASCADE,related_name="visual_attachments")
    asset = models.ForeignKey(AdaptationVisualAsset,on_delete=models.PROTECT,related_name="attachments")
    resource_key = models.CharField(max_length=40,validators=[RegexValidator(r"\A[a-z][a-z0-9_]{0,39}\Z")])
    sha256 = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["adaptation","resource_key"],name="visual_attachment_unique")]

    def save(self,*args,**kwargs):
        if self.adaptation.status == "published":
            raise ValidationError("No se pueden cambiar los recursos de una publicación.")
        if self.asset.source_id != self.adaptation.source_id or self.sha256 != self.asset.sha256:
            raise ValidationError("El recurso no corresponde a la fuente y hash de la adaptación.")
        self.full_clean()
        return super().save(*args,**kwargs)


class GeminiRequest(models.Model):
    class Purpose(models.TextChoices):
        ADAPTATION = "adaptation", "Adaptación"
        ANALYSIS = "analysis", "Análisis"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        PROCESSING = "processing", "Procesando"
        SUCCEEDED = "succeeded", "Finalizada"
        ERROR = "error", "Error"
        UNKNOWN = "unknown", "Resultado desconocido"

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    request_key = models.UUIDField(default=uuid4, unique=True, editable=False)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gemini_requests")
    purpose = models.CharField(max_length=16, choices=Purpose.choices)
    adaptation = models.OneToOneField(ActivityAdaptation, on_delete=models.CASCADE, null=True, blank=True, related_name="gemini_request")
    analysis = models.ForeignKey("learning.LearningAnalysis", on_delete=models.CASCADE, null=True, blank=True, related_name="gemini_requests")
    analysis_revision = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    next_eligible_at = models.DateTimeField(null=True, blank=True)
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)
    error_code = models.CharField(max_length=64, blank=True, validators=[RegexValidator(r"\A[a-z][a-z0-9_]*\Z")])
    validation_diagnostics = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.CheckConstraint(condition=(
                models.Q(purpose="adaptation", adaptation__isnull=False, analysis__isnull=True, analysis_revision__isnull=True)
                | models.Q(purpose="analysis", adaptation__isnull=True, analysis__isnull=False,
                           analysis_revision__isnull=False, analysis_revision__gte=1)
            ), name="gemini_request_destination_valid"),
            models.UniqueConstraint(fields=["analysis", "analysis_revision"], condition=models.Q(purpose="analysis"), name="gemini_analysis_revision_unique"),
            models.CheckConstraint(condition=models.Q(status__in=["pending", "processing", "succeeded", "error", "unknown"]), name="gemini_request_status_valid"),
            models.CheckConstraint(condition=models.Q(started_at__isnull=True) | models.Q(started_at__gte=models.F("created_at")), name="gemini_request_start_valid"),
            models.CheckConstraint(condition=models.Q(finished_at__isnull=True) | models.Q(finished_at__gte=models.F("created_at")), name="gemini_request_finish_valid"),
        ]

    def clean(self):
        super().clean()
        from .schemas import validate_diagnostics
        validate_diagnostics(self.validation_diagnostics)
        if self.status == self.Status.PROCESSING and (
            self.started_at is None or self.lease_expires_at is None or self.lease_expires_at <= self.started_at
        ):
            raise ValidationError("Procesar requiere un inicio y una reserva vigente.")
        if self.status in (self.Status.SUCCEEDED, self.Status.ERROR, self.Status.UNKNOWN) and self.finished_at is None:
            raise ValidationError("Una solicitud terminada requiere fecha de finalización.")
        if self.status in (self.Status.SUCCEEDED, self.Status.UNKNOWN) and self.started_at is None:
            raise ValidationError("Ese resultado requiere una llamada iniciada.")
        if self.started_at and self.finished_at and self.finished_at < self.started_at:
            raise ValidationError("La finalización no puede preceder al inicio.")

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        database = using or router.db_for_write(type(self), instance=self)
        creating = self._state.adding
        identity = ("request_key", "requested_by_id", "purpose", "adaptation_id", "analysis_id", "analysis_revision", "created_at")
        with transaction.atomic(using=database):
            candidate = self
            if creating:
                if force_update or update_fields is not None or self.status != self.Status.PENDING:
                    raise ValidationError("Una solicitud nueva comienza pendiente.")
            else:
                previous = type(self).objects.using(database).select_for_update().get(pk=self.pk)
                if force_insert or previous.status in (self.Status.SUCCEEDED, self.Status.ERROR, self.Status.UNKNOWN):
                    raise ValidationError("La solicitud terminada es inmutable; un reintento necesita otra revisión.")
                if update_fields is not None:
                    if not update_fields:
                        return
                    mutable = {"status", "started_at", "finished_at", "lease_expires_at", "next_eligible_at", "input_tokens", "output_tokens", "error_code", "validation_diagnostics"}
                    if set(update_fields) - mutable:
                        raise ValidationError("El destino y la identidad de la solicitud son inmutables.")
                    candidate = deepcopy(previous)
                    for field in update_fields:
                        setattr(candidate, field, getattr(self, field))
                if any(getattr(previous, field) != getattr(candidate, field) for field in identity):
                    raise ValidationError("El destino y la identidad de la solicitud son inmutables.")
                transitions = {"pending": {"pending", "processing", "error"}, "processing": {"processing", "succeeded", "error", "unknown"}}
                if candidate.status not in transitions[previous.status]:
                    raise ValidationError("La transición de la solicitud no es válida.")
            candidate.full_clean()
            if creating:
                user = self._meta.get_field("requested_by").remote_field.model.objects.using(database).get(pk=self.requested_by_id)
                if not can_publish(user) or not EmailAddress.objects.filter(user=user, primary=True, verified=True).exists():
                    raise ValidationError("La solicitud requiere una cuenta docente o administrativa verificada.")
                if self.purpose == self.Purpose.ADAPTATION:
                    from .access import visible_adaptations
                    if not visible_adaptations(user).filter(pk=self.adaptation_id).exists():
                        raise ValidationError("La adaptación no está autorizada.")
                else:
                    from learning.access import visible_analyses
                    if not visible_analyses(user).filter(pk=self.analysis_id, revision=self.analysis_revision).exists():
                        raise ValidationError("El análisis o su revisión no están autorizados.")
            models.Model.save(candidate, using=database, force_insert=creating, force_update=not creating)
            if candidate is not self:
                for field in self._meta.concrete_fields:
                    setattr(self, field.attname, getattr(candidate, field.attname))
