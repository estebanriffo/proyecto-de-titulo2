"""Eliminación de resultados caducados, sin renovar plazos ni registrar contenido."""
from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from adaptations.models import GeminiRequest
from .models import LearningAnalysis, StudentActivityRun, StudentInteractionEvent, StudentRunStartRequest


def _expired_reports(now):
    return LearningAnalysis.objects.filter(
        Q(expires_at__lte=now) | Q(source_runs__expires_at__lte=now)
        | Q(trigger_run__expires_at__lte=now)
    ).distinct()


def purge_learning_data(*, batch_size=200, dry_run=False):
    if not 1 <= batch_size <= 1000:
        raise ValueError("El lote debe contener entre 1 y 1000 ejecuciones.")
    now = timezone.now()
    totals = {"runs": 0, "events": 0, "analyses": 0, "requests": 0, "start_requests": 0, "busy": False}
    if dry_run:
        runs = StudentActivityRun.objects.filter(expires_at__lte=now)
        reports = _expired_reports(now)
        totals.update(runs=runs.count(), events=StudentInteractionEvent.objects.filter(run__in=runs).count(),
            analyses=reports.count(), requests=GeminiRequest.objects.filter(analysis__in=reports).count(),
            start_requests=StudentRunStartRequest.objects.filter(run__in=runs).count())
        return totals
    while True:
        with transaction.atomic():
            # Serializa únicamente limpiezas, también entre procesos del trabajador.
            # No bloquea el procesamiento de informes de otros usuarios.
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_try_advisory_xact_lock(%s)", [1748029030])
                if not cursor.fetchone()[0]:
                    totals["busy"] = True
                    return totals
            run_ids = list(StudentActivityRun.objects.filter(expires_at__lte=now)
                .order_by("pk").select_for_update().values_list("pk", flat=True)[:batch_size])
            report_ids = set(_expired_reports(now).order_by("pk").values_list("pk", flat=True)[:batch_size])
            # Un informe más reciente también se elimina si depende de una ejecución vencida.
            report_ids.update(LearningAnalysis.objects.filter(
                Q(source_runs__pk__in=run_ids) | Q(trigger_run_id__in=run_ids)
            ).values_list("pk", flat=True))
            if not run_ids and not report_ids:
                return totals
            owners = LearningAnalysis.objects.filter(pk__in=report_ids).values_list("owner_id", flat=True)
            # Mismo orden de bloqueo que la reserva/materialización del proveedor.
            list(get_user_model().objects.filter(pk__in=owners).order_by("pk").select_for_update())
            reports = LearningAnalysis.objects.filter(pk__in=report_ids).order_by("pk")
            list(reports.select_for_update())
            _, deleted_reports = reports.delete()
            _, deleted_runs = StudentActivityRun.objects.filter(pk__in=run_ids).delete()
            for result in (deleted_reports, deleted_runs):
                for key, label in (("runs", "learning.StudentActivityRun"), ("events", "learning.StudentInteractionEvent"),
                        ("analyses", "learning.LearningAnalysis"), ("requests", "adaptations.GeminiRequest"),
                        ("start_requests", "learning.StudentRunStartRequest")):
                    totals[key] += result.get(label, 0)
