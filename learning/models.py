import json
from copy import deepcopy
from datetime import timedelta
from uuid import uuid4

from allauth.account.models import EmailAddress
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models, router, transaction
from django.utils import timezone

from accounts.access import can_manage_accounts
from activities.access import can_publish, visible_activities
from activities.models import Activity
from activities.assignments import assigned_to, assignment_gate, activity_read_lock
from adaptations.models import ActivityAdaptation

from .access import recording_students
from .snapshots import content_snapshot


_UNLOADED_PUBLICATION = object()


def published_snapshot(activity, *, using, _loaded_adaptation=_UNLOADED_PUBLICATION):
    # El argumento interno solo se usa con el JOIN recién leído de la base.
    # Los demás llamadores siguen consultando la publicación de nuevo.
    adaptation = _loaded_adaptation
    if adaptation is _UNLOADED_PUBLICATION:
        adaptation = ActivityAdaptation.objects.using(using).filter(
            activity=activity, status=ActivityAdaptation.Status.PUBLISHED,
        ).first()
    if (not activity.is_active or adaptation is None or adaptation.activity_id != activity.pk
            or adaptation.status != ActivityAdaptation.Status.PUBLISHED or not adaptation.template_version):
        raise ValidationError("La actividad no tiene una copia adaptable publicada.", code="activity_not_compatible")
    return content_snapshot(adaptation)


class StudentActivityRunQuerySet(models.QuerySet):
    def unexpired(self):
        return self.filter(expires_at__gt=timezone.now())


class StudentActivityRun(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "En curso"
        COMPLETED = "completed", "Finalizada"
        ABANDONED = "abandoned", "Abandonada"

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    start_request_key = models.UUIDField(default=uuid4, unique=True, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activity_runs",
        verbose_name="estudiante",
    )
    activity = models.ForeignKey(Activity, on_delete=models.PROTECT, related_name="student_runs")
    content_revision = models.PositiveIntegerField(editable=False)
    content_sha256 = models.CharField(
        max_length=64, editable=False, validators=[RegexValidator(r"\A[0-9a-f]{64}\Z")],
    )
    unit_manifest = models.JSONField(default=list, editable=False)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.IN_PROGRESS)
    last_event_sequence = models.PositiveIntegerField(default=0, editable=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    completed_at = models.DateTimeField(null=True, blank=True, editable=False)
    expires_at = models.DateTimeField(editable=False)

    objects = StudentActivityRunQuerySet.as_manager()

    SNAPSHOT_FIELDS = ("content_revision", "content_sha256", "unit_manifest")
    FIXED_FIELDS = (
        "student_id", "activity_id", "start_request_key", "content_revision", "content_sha256",
        "unit_manifest", "created_at", "expires_at",
    )
    MUTABLE_FIELDS = frozenset(("status", "last_event_sequence", "completed_at"))

    class Meta:
        ordering = ["-created_at", "id"]
        verbose_name = "ejecución estudiantil"
        verbose_name_plural = "ejecuciones estudiantiles"
        constraints = [
            models.UniqueConstraint(
                fields=["student", "activity", "content_revision"],
                condition=models.Q(status="in_progress"), name="learning_one_open_run",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["in_progress", "completed", "abandoned"]),
                name="learning_run_status_valid",
            ),
            models.CheckConstraint(condition=models.Q(content_revision__gte=1), name="learning_run_revision_positive"),
            models.CheckConstraint(
                condition=models.Q(content_sha256__regex=r"^[0-9a-f]{64}$"), name="learning_run_hash_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status="completed", completed_at__isnull=False, completed_at__gte=models.F("created_at"),
                             completed_at__lte=models.F("expires_at"))
                    | models.Q(status__in=["in_progress", "abandoned"], completed_at__isnull=True)
                ),
                name="learning_run_completion_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("created_at")) & models.Q(
                    expires_at__lte=models.F("created_at") + timedelta(days=90),
                ),
                name="learning_run_retention_valid",
            ),
        ]

    def __str__(self):
        return f"Ejecución {self.pk} · {self.get_status_display()}"

    def _current_snapshot(self, database, *, lock=False):
        user_model = self._meta.get_field("student").remote_field.model
        student = recording_students(using=database).filter(pk=self.student_id).first()
        if student is None:
            if not user_model.objects.using(database).filter(pk=self.student_id).exists():
                raise ValidationError({"student": "Indica un estudiante habilitado."})
            raise ValidationError({"student": "El registro requiere una cuenta estudiantil activa y verificada."})
        activities = assigned_to(Activity.objects.using(database).filter(is_active=True), student.pk)
        if lock:
            activity_read_lock(self.activity_id, using=database)
        activity = activities.select_related("adaptation").filter(pk=self.activity_id).first()
        if activity is None:
            raise ValidationError({"activity": "La actividad no está autorizada para el estudiante."})
        return published_snapshot(activity, using=database,
            _loaded_adaptation=activity._state.fields_cache["adaptation"])

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        database = using or router.db_for_write(type(self), instance=self)
        creating = self._state.adding
        if update_fields is not None:
            update_fields = frozenset(update_fields)
            if not update_fields:
                return
            if update_fields - self.MUTABLE_FIELDS:
                raise ValueError("La identidad, revisión y caducidad de una ejecución son inmutables.")
        with transaction.atomic(using=database):
            assignment_gate(using=database)
            candidate = self
            if self._state.adding:
                if force_update or update_fields is not None or self.status != self.Status.IN_PROGRESS or self.last_event_sequence != 0:
                    raise ValidationError("Una ejecución nueva debe comenzar en curso y sin eventos.")
                snapshot = self._current_snapshot(database, lock=True)
                for field, value in snapshot.items():
                    supplied = getattr(self, field)
                    if supplied not in (None, "", []) and supplied != value:
                        raise ValidationError({field: "La revisión y sus unidades se toman de la publicación del servidor."})
                    setattr(self, field, value)
                self.created_at = timezone.now()
                self.expires_at = self.created_at + timedelta(days=min(settings.LEARNING_RETENTION_DAYS, 90))
            else:
                if force_insert:
                    raise ValueError("No se puede insertar una ejecución existente.")
                previous = type(self).objects.using(database).select_for_update().get(pk=self.pk)
                if previous.status != self.Status.IN_PROGRESS:
                    raise ValidationError("La ejecución está cerrada.", code="run_closed")
                if previous.expires_at <= timezone.now():
                    raise ValidationError("La ejecución ha caducado.", code="run_expired")
                if update_fields is not None:
                    candidate = deepcopy(previous)
                    for field in update_fields:
                        setattr(candidate, field, deepcopy(getattr(self, field)))
                if any(getattr(candidate, field) != getattr(previous, field) for field in self.FIXED_FIELDS):
                    raise ValidationError("La identidad, revisión y caducidad de una ejecución son inmutables.")
                if type(candidate.last_event_sequence) is not int or candidate.last_event_sequence < previous.last_event_sequence:
                    raise ValidationError("La secuencia de eventos no puede retroceder.", code="event_sequence_conflict")
                snapshot = candidate._current_snapshot(database)
                if any(getattr(candidate, field) != value for field, value in snapshot.items()):
                    raise ValidationError("La revisión publicada no coincide con la ejecución.", code="run_content_changed")
            if not creating and update_fields == {"last_event_sequence"}:
                # La fila bloqueada aporta todos los demás campos sin cambios.
                # Se mantienen arriba vigencia, permisos, instantánea y monotonía;
                # solo se valida y escribe el contador que realmente cambia.
                field = self._meta.get_field("last_event_sequence")
                candidate.last_event_sequence = field.clean(candidate.last_event_sequence, candidate)
            else:
                candidate.full_clean()
            models.Model.save(candidate, using=database, force_insert=creating, force_update=not creating,
                update_fields=None if creating else update_fields)
            if creating:
                StudentRunStartRequest.objects.using(database).create(id=self.start_request_key, run=self)
            if candidate is not self:
                for field in self._meta.concrete_fields:
                    setattr(self, field.attname, getattr(candidate, field.attname))
                self._state.fields_cache.clear()


class StudentRunStartRequest(models.Model):
    """Claves de inicio/reanudación: un reenvío tardío conserva su ejecución."""

    id = models.UUIDField(primary_key=True, editable=False)
    run = models.ForeignKey(StudentActivityRun, on_delete=models.CASCADE, related_name="start_requests")

    class Meta:
        verbose_name = "solicitud de inicio estudiantil"
        verbose_name_plural = "solicitudes de inicio estudiantil"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Las claves de inicio no pueden reasignarse.")
        kwargs["force_insert"] = True
        self.full_clean()
        return super().save(*args, **kwargs)


class StudentInteractionEvent(models.Model):
    class Kind(models.TextChoices):
        ANSWER = "answer", "Respuesta"
        HINT = "hint", "Pista"

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    run = models.ForeignKey(StudentActivityRun, on_delete=models.CASCADE, related_name="events")
    unit_key = models.CharField("unidad evaluable", max_length=128)
    kind = models.CharField("tipo", max_length=8, choices=Kind.choices)
    is_correct = models.BooleanField("resultado calculado", null=True, blank=True)
    hint_index = models.PositiveSmallIntegerField("índice de pista", null=True, blank=True)
    sequence = models.PositiveIntegerField("orden del evento", editable=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["sequence", "id"]
        verbose_name = "evento de interacción estudiantil"
        verbose_name_plural = "eventos de interacción estudiantil"
        constraints = [
            models.UniqueConstraint(fields=["run", "sequence"], name="learning_event_sequence_unique"),
            models.CheckConstraint(condition=models.Q(sequence__gte=1), name="learning_event_sequence_positive"),
            models.CheckConstraint(
                condition=(
                    models.Q(kind="answer", is_correct__isnull=False, hint_index__isnull=True)
                    | models.Q(kind="hint", is_correct__isnull=True, hint_index__isnull=False,
                               hint_index__gte=0, hint_index__lte=2)
                ),
                name="learning_event_payload_valid",
            ),
        ]

    def __str__(self):
        return f"Evento {self.pk} · {self.get_kind_display()}"

    def clean(self):
        super().clean()
        self._validate_payload()

    def _validate_payload(self):
        if self.kind == self.Kind.ANSWER:
            if type(self.is_correct) is not bool or self.hint_index is not None:
                raise ValidationError("Una respuesta requiere un resultado booleano y no admite índice de pista.")
        elif self.kind == self.Kind.HINT:
            if self.is_correct is not None or type(self.hint_index) is not int or not 0 <= self.hint_index <= 2:
                raise ValidationError("Una pista requiere un índice entero desde cero y no admite resultado de corrección.")
        else:
            raise ValidationError({"kind": "Selecciona respuesta o pista."})

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        if not self._state.adding or force_update or update_fields is not None:
            raise ValidationError("Los eventos aceptados son inmutables.", code="event_immutable")
        # Evita las conversiones implícitas de BooleanField/IntegerField antes de validar.
        self._validate_payload()
        database = using or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=database):
            assignment_gate(using=database)
            try:
                run = StudentActivityRun.objects.using(database).select_for_update().get(pk=self.run_id)
            except StudentActivityRun.DoesNotExist:
                raise ValidationError({"run": "Indica una ejecución existente."}) from None
            if run.status != StudentActivityRun.Status.IN_PROGRESS:
                raise ValidationError("La ejecución está cerrada.", code="run_closed")
            snapshot = run._current_snapshot(database)
            if any(getattr(run, field) != value for field, value in snapshot.items()):
                raise ValidationError("La revisión publicada no coincide con la ejecución.", code="run_content_changed")
            unit = next((unit for unit in run.unit_manifest if unit["unit_key"] == self.unit_key), None)
            if unit is None:
                raise ValidationError({"unit_key": "La unidad no pertenece a esta ejecución."})
            if self.kind == self.Kind.HINT and self.hint_index >= unit["hint_count"]:
                raise ValidationError({"hint_index": "La pista no está habilitada para esta unidad."})
            expected_sequence = run.last_event_sequence + 1
            if self.sequence is not None and (type(self.sequence) is not int or self.sequence != expected_sequence):
                raise ValidationError({"sequence": "El orden se asigna en el servidor sin saltos ni repeticiones."})
            self.sequence = expected_sequence
            self.created_at = timezone.now()
            if self.created_at >= run.expires_at:
                raise ValidationError("La ejecución ha caducado.", code="run_expired")
            if self.created_at < run.created_at:
                raise ValidationError("La recepción del evento no puede preceder al inicio de la ejecución.")
            self.run = run
            self.full_clean()
            models.Model.save(self, using=database, force_insert=True)
            run.last_event_sequence = self.sequence
            run.save(update_fields=["last_event_sequence"])

    def delete(self, *args, **kwargs):
        raise ValidationError("Elimina la ejecución completa para borrar sus eventos.", code="event_immutable")


def analysis_staff_member(user):
    return can_publish(user) and EmailAddress.objects.filter(user=user, primary=True, verified=True).exists()


class LearningAnalysisQuerySet(models.QuerySet):
    def unexpired(self):
        return self.filter(expires_at__gt=timezone.now())


class LearningAnalysis(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        PROCESSING = "processing", "En proceso"
        DRAFT = "draft", "Pendiente de revisión"
        REVIEWED = "reviewed", "Revisado"
        ERROR = "error", "Error"
        INSUFFICIENT_DATA = "insufficient_data", "Sin resultados suficientes"
        INVALIDATED = "invalidated", "Invalidado"

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="learning_analyses")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_learning_analyses")
    trigger_run = models.OneToOneField(StudentActivityRun, on_delete=models.CASCADE, related_name="triggered_analysis")
    source_runs = models.ManyToManyField(
        StudentActivityRun, through="LearningAnalysisEvidence", related_name="evidence_for_analyses",
    )
    cutoff_at = models.DateTimeField(editable=False)
    evidence_snapshot = models.JSONField(default=dict, blank=True)
    content = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    revision = models.PositiveIntegerField(default=1, editable=False)
    model_id = models.CharField(max_length=120, blank=True)
    prompt_version = models.CharField(max_length=120, default="learning-analysis-v1")
    error_code = models.CharField(
        max_length=64, blank=True,
        validators=[RegexValidator(r"\A[a-z][a-z0-9_]*\Z", "Usa un código técnico breve sin detalles privados.")],
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="reviewed_learning_analyses",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    generated_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(editable=False, db_index=True)

    objects = LearningAnalysisQuerySet.as_manager()
    FIXED_FIELDS = ("student_id", "owner_id", "trigger_run_id", "cutoff_at", "created_at", "expires_at")
    UPDATE_FIELDS = frozenset((
        "evidence_snapshot", "content", "status", "model_id", "prompt_version", "error_code",
        "reviewed_by", "reviewed_at", "generated_at",
    ))

    class Meta:
        ordering = ["-created_at", "id"]
        verbose_name = "análisis pedagógico"
        verbose_name_plural = "análisis pedagógicos"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["pending", "processing", "draft", "reviewed", "error", "insufficient_data", "invalidated"]),
                name="learning_analysis_status_valid",
            ),
            models.CheckConstraint(condition=models.Q(revision__gte=1), name="learning_analysis_revision_positive"),
            models.CheckConstraint(
                condition=models.Q(cutoff_at__lte=models.F("created_at")), name="learning_analysis_cutoff_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("created_at")) & models.Q(
                    expires_at__lte=models.F("created_at") + timedelta(days=90)),
                name="learning_analysis_retention_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(generated_at__isnull=True) | models.Q(
                    generated_at__gte=models.F("created_at"), generated_at__lt=models.F("expires_at")),
                name="learning_analysis_generation_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status="reviewed", reviewed_by__isnull=False, reviewed_at__isnull=False,
                             generated_at__isnull=False, reviewed_at__gte=models.F("generated_at"),
                             reviewed_at__lt=models.F("expires_at"))
                    | (~models.Q(status="reviewed") & models.Q(reviewed_by__isnull=True, reviewed_at__isnull=True))
                ),
                name="learning_analysis_review_valid",
            ),
        ]

    def __str__(self):
        return f"Análisis {self.pk} · {self.get_status_display()}"

    def clean(self):
        super().clean()
        errors = {}
        for name, limit in (("content", 64 * 1024), ("evidence_snapshot", 256 * 1024)):
            try:
                value = getattr(self, name)
                encoded = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
                if not isinstance(value, dict) or len(encoded) > limit:
                    raise ValueError
            except (TypeError, ValueError, RecursionError):
                errors[name] = "Usa un objeto JSON válido dentro del límite del campo."
        if self.status in (self.Status.DRAFT, self.Status.REVIEWED) and (not self.content or not self.generated_at):
            errors["content"] = "Un informe generado requiere contenido y fecha de generación."
        if self.content and "content" not in errors:
            from .schemas import validate_analysis_content
            try:
                self.content = validate_analysis_content(self.content, self.evidence_snapshot.get("projection", {}).get("evidence_refs", []))
            except ValidationError as error:
                errors["content"] = error.messages
        if self.status == self.Status.INVALIDATED and (self.reviewed_by_id or self.reviewed_at):
            errors["reviewed_at"] = "Un informe invalidado no conserva una confirmación de revisión vigente."
        if errors:
            raise ValidationError(errors)

    def _eligible_evidence(self, run, database):
        if run.student_id != self.student_id or run.status != StudentActivityRun.Status.COMPLETED:
            raise ValidationError("La evidencia debe ser una ejecución finalizada del mismo estudiante.")
        if run.completed_at is None or run.completed_at > self.cutoff_at:
            raise ValidationError("No se puede incorporar evidencia posterior a la fecha de corte.")
        if run.expires_at <= timezone.now():
            raise ValidationError("La evidencia ha caducado.", code="analysis_evidence_expired")
        owner_model = self._meta.get_field("owner").remote_field.model
        owner = owner_model.objects.using(database).get(pk=self.owner_id)
        if not analysis_staff_member(owner) or not assigned_to(visible_activities(owner).using(database), self.student_id).filter(
            pk=run.activity_id,
        ).exists():
            raise ValidationError("El destinatario no conserva autorización sobre la evidencia.", code="analysis_evidence_forbidden")

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        database = using or router.db_for_write(type(self), instance=self)
        creating = self._state.adding
        if update_fields is not None:
            update_fields = frozenset(update_fields)
            if not update_fields:
                return
            if update_fields - self.UPDATE_FIELDS:
                raise ValueError("La identidad, fecha de corte, revisión y caducidad se gestionan en el servidor.")
        with transaction.atomic(using=database):
            assignment_gate(using=database)
            candidate = self
            if creating:
                if force_update or update_fields is not None or self.revision != 1 or self.status != self.Status.PENDING:
                    raise ValidationError("Un análisis nuevo comienza pendiente y en la revisión 1.")
                try:
                    trigger = StudentActivityRun.objects.using(database).select_for_update().select_related("activity").get(pk=self.trigger_run_id)
                except StudentActivityRun.DoesNotExist:
                    raise ValidationError({"trigger_run": "Indica una ejecución finalizada existente."}) from None
                for field, value in (("student_id", trigger.student_id), ("owner_id", trigger.activity.owner_id)):
                    if getattr(self, field) is not None and getattr(self, field) != value:
                        raise ValidationError({field.removesuffix("_id"): "La identidad se deriva de la ejecución de referencia."})
                    setattr(self, field, value)
                self.created_at = timezone.now()
                self.cutoff_at = trigger.completed_at
                if self.cutoff_at is None:
                    raise ValidationError({"trigger_run": "La ejecución de referencia todavía no ha finalizado."})
                self.expires_at = min(
                    self.created_at + timedelta(days=min(settings.LEARNING_RETENTION_DAYS, 90)), trigger.expires_at,
                )
                self._eligible_evidence(trigger, database)
            else:
                if force_insert:
                    raise ValueError("No se puede insertar un análisis existente.")
                previous = type(self).objects.using(database).select_for_update().get(pk=self.pk)
                if self.revision != previous.revision:
                    raise ValidationError("La revisión del análisis cambió.", code="analysis_revision_conflict")
                if update_fields is not None:
                    candidate = deepcopy(previous)
                    for field in update_fields:
                        setattr(candidate, field, deepcopy(getattr(self, field)))
                if any(getattr(candidate, field) != getattr(previous, field) for field in self.FIXED_FIELDS):
                    raise ValidationError("La identidad, fecha de corte y caducidad del análisis son inmutables.")
                if previous.status == self.Status.INVALIDATED:
                    raise ValidationError("El análisis invalidado no puede reutilizarse.")
                if previous.status == self.Status.REVIEWED and (
                    candidate.status != self.Status.INVALIDATED or any(
                        getattr(candidate, field) != getattr(previous, field)
                        for field in ("content", "generated_at", "model_id", "prompt_version", "error_code")
                    )
                ):
                    raise ValidationError("La interpretación revisada es inmutable; invalídala si pierde vigencia.")
                if previous.evidence_snapshot and candidate.evidence_snapshot != previous.evidence_snapshot:
                    raise ValidationError("La instantánea de evidencia no puede sustituirse.")
                if candidate.status == self.Status.INVALIDATED:
                    candidate.reviewed_by_id = candidate.reviewed_at = None
                else:
                    if previous.expires_at <= timezone.now():
                        raise ValidationError("El análisis ha caducado.", code="analysis_expired")
                    for run in previous.source_runs.using(database).all():
                        candidate._eligible_evidence(run, database)
            candidate.full_clean()
            if candidate.reviewed_by_id:
                reviewer_model = self._meta.get_field("reviewed_by").remote_field.model
                reviewer = reviewer_model.objects.using(database).get(pk=candidate.reviewed_by_id)
                if not analysis_staff_member(reviewer) or (reviewer.pk != candidate.owner_id and not can_manage_accounts(reviewer)):
                    raise ValidationError({"reviewed_by": "La revisión requiere el destinatario o un administrador autorizado."})
            models.Model.save(candidate, using=database, force_insert=creating, force_update=not creating)
            if creating:
                LearningAnalysisEvidence.objects.using(database).create(analysis=self, run=trigger)
            if candidate is not self:
                for field in self._meta.concrete_fields:
                    setattr(self, field.attname, getattr(candidate, field.attname))
                self._state.fields_cache.clear()


class LearningAnalysisEvidence(models.Model):
    analysis = models.ForeignKey(LearningAnalysis, on_delete=models.CASCADE, related_name="evidence_links")
    run = models.ForeignKey(StudentActivityRun, on_delete=models.RESTRICT, related_name="analysis_evidence_links")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["analysis", "run"], name="learning_analysis_evidence_unique")]
        verbose_name = "evidencia de análisis"
        verbose_name_plural = "evidencias de análisis"

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        if not self._state.adding or force_update or update_fields is not None:
            raise ValidationError("Las relaciones de evidencia son inmutables.")
        database = using or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=database):
            assignment_gate(using=database)
            try:
                analysis = LearningAnalysis.objects.using(database).select_for_update().get(pk=self.analysis_id)
                run = StudentActivityRun.objects.using(database).get(pk=self.run_id)
            except (LearningAnalysis.DoesNotExist, StudentActivityRun.DoesNotExist):
                raise ValidationError("Indica un informe y una ejecución existentes.") from None
            if analysis.status != LearningAnalysis.Status.PENDING or analysis.evidence_snapshot or analysis.content:
                raise ValidationError("La evidencia solo se prepara antes de generar la instantánea del informe.")
            if analysis.expires_at <= timezone.now():
                raise ValidationError("El análisis ha caducado.")
            analysis._eligible_evidence(run, database)
            existing = analysis.source_runs.using(database).all()
            if existing.count() >= min(settings.LEARNING_ANALYSIS_HISTORY_LIMIT, 20):
                raise ValidationError("El informe supera el límite de ejecuciones de evidencia.")
            activities = set(existing.values_list("activity_id", flat=True)) | {run.activity_id}
            if len(activities) > min(settings.LEARNING_ANALYSIS_ACTIVITY_LIMIT, 10):
                raise ValidationError("El informe supera el límite de actividades de evidencia.")
            self.full_clean()
            models.Model.save(self, using=database, force_insert=True)
            expiry = min(analysis.expires_at, run.expires_at)
            LearningAnalysis.objects.using(database).filter(pk=analysis.pk).update(expires_at=expiry)
            self.analysis = analysis
            self.analysis.expires_at = expiry

    def delete(self, *args, **kwargs):
        raise ValidationError("Elimina el informe completo para retirar su evidencia.")
