"""Reservas técnicas de correo; no almacenan mensajes ni imágenes."""
from django.conf import settings
from django.db import models


class SupportSubmission(models.Model):
    class Category(models.TextChoices):
        ACCOUNT = "account", "Acceso a la cuenta"
        TECHNICAL = "technical", "Problema técnico"
        CONTENT = "content", "Actividades y contenido"
        SUGGESTION = "suggestion", "Sugerencia"
        OTHER = "other", "Otro"

    class Status(models.TextChoices):
        PROCESSING = "processing", "Enviando"
        ACCEPTED = "accepted", "Enviado"
        FAILED = "failed", "No enviado"
        UNKNOWN = "unknown", "Envío no confirmado"

    request_key = models.UUIDField(primary_key=True, editable=False)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    payload_digest = models.CharField(max_length=64, editable=False)
    category = models.CharField(max_length=20, choices=Category.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PROCESSING)
    error_code = models.CharField(max_length=32, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    lease_expires_at = models.DateTimeField()
    expires_at = models.DateTimeField()

    class Meta:
        ordering = ["-started_at", "request_key"]
        indexes = [
            models.Index(fields=["submitted_by", "started_at"], name="support_owner_started"),
            models.Index(fields=["expires_at"], name="support_expiry"),
        ]
        constraints = [
            models.CheckConstraint(condition=models.Q(category__in=["account", "technical", "content", "suggestion", "other"]), name="support_valid_category"),
            models.CheckConstraint(condition=(
                models.Q(status="processing", finished_at__isnull=True, error_code="")
                | models.Q(status="accepted", finished_at__isnull=False, error_code="")
                | (models.Q(status__in=["failed", "unknown"], finished_at__isnull=False)
                   & models.Q(error_code__in=["configuration", "credentials", "test_recipient", "sender", "quota", "rejected", "uncertain"]))
            ), name="support_result_consistent"),
            models.CheckConstraint(condition=models.Q(lease_expires_at__gt=models.F("started_at")) & models.Q(expires_at__gt=models.F("lease_expires_at")), name="support_valid_dates"),
        ]
