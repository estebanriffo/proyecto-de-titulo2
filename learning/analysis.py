"""Ventana histórica y proyección educativa sin identidad ni fechas exactas."""
import json
from copy import deepcopy

from django.conf import settings
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.db.models import F

from activities.access import visible_activities
from activities.assignments import assigned_to
from adaptations.models import ActivityAdaptation
from .access import can_record_results, visible_analyses
from .metrics import run_metrics
from .models import LearningAnalysis, LearningAnalysisEvidence, StudentActivityRun


def _projection(entries, flags):
    refs = [entry["ref"] for entry in entries]
    projection = {"evidence_refs": refs, "runs_count": len(entries), "activities_count": len({entry["activity_ref"] for entry in entries}),
        "limitations": flags, "runs": [{key: value for key, value in entry.items() if key not in {"run_id", "activity_id"}} for entry in entries]}
    if len(json.dumps(projection, ensure_ascii=False)) <= 30000:
        return projection
    groups = {}
    for entry in entries:
        group = groups.setdefault(entry["activity_ref"], {"activity_ref": entry["activity_ref"], "evidence_refs": [],
            "objectives": [], "formats": [], "content_variants": [], "supports_variants": [], "totals_over_runs": {}})
        group["evidence_refs"].append(entry["ref"])
        for key, value in (("objectives", entry["objective"][:300]), ("formats", entry["format"]),
            ("content_variants", entry["content_variant"]), ("supports_variants", entry["supports"])):
            if value not in group[key]:
                group[key].append(value)
        for key in ("units_expected", "units_answered", "first_attempt_correct", "units_resolved", "correct_attempts", "incorrect_attempts", "hints_requested"):
            group["totals_over_runs"][key] = group["totals_over_runs"].get(key, 0) + entry["metrics"][key]
    projection.pop("runs")
    projection["activity_groups"] = list(groups.values())
    projection["limitations"] = {**flags, "grouped_for_size": True, "objective_text_limited": True}
    # Con un máximo de 20 ejecuciones/10 actividades y objetivos acotados, el agrupado cabe.
    if len(json.dumps(projection, ensure_ascii=False)) > 30000:
        raise ValidationError("El resumen educativo supera el límite permitido.", code="analysis_context_too_large")
    return projection


def prepare_analysis(analysis_id):
    with transaction.atomic():
        report = LearningAnalysis.objects.select_for_update().select_related("owner", "student", "trigger_run").get(pk=analysis_id)
        if not visible_analyses(report.owner).filter(pk=report.pk).exists() or not can_record_results(report.student):
            raise PermissionDenied
        if report.evidence_snapshot:
            return report
        if report.status != "pending":
            raise ValidationError("El informe ya no admite nueva evidencia.")
        all_history = StudentActivityRun.objects.filter(student=report.student, status="completed", completed_at__lte=report.cutoff_at).exclude(pk=report.trigger_run_id)
        allowed_activities = assigned_to(visible_activities(report.owner).filter(is_active=True), report.student_id)
        eligible = all_history.unexpired().filter(activity__in=allowed_activities)
        maximum = min(settings.LEARNING_ANALYSIS_HISTORY_LIMIT, 20)
        activity_limit = min(settings.LEARNING_ANALYSIS_ACTIVITY_LIMIT, 10)
        chosen, activities = [report.trigger_run], {report.trigger_run.activity_id}
        flags = {"limited_by_permissions": all_history.exclude(activity__in=allowed_activities).exists(),
            "limited_by_expiry": all_history.exclude(pk__in=all_history.unexpired()).exists(), "limited_by_size": False,
            "single_run": False, "different_tasks_are_not_equal_difficulty": True}
        for run in eligible.order_by("-completed_at", "id").iterator():
            if len(chosen) >= maximum:
                flags["limited_by_size"] = True
                break
            if run.activity_id not in activities and len(activities) >= activity_limit:
                flags["limited_by_size"] = True
                continue
            chosen.append(run)
            activities.add(run.activity_id)
        chosen.sort(key=lambda run: (run.completed_at, str(run.pk)))
        for run in chosen:
            if run.pk != report.trigger_run_id and not report.evidence_links.filter(run=run).exists():
                LearningAnalysisEvidence.objects.create(analysis=report, run=run)
        entries, activity_refs, variant_refs = [], {}, {}
        for index, run in enumerate(chosen, 1):
            adaptation = ActivityAdaptation.objects.get(activity_id=run.activity_id, status="published")
            activity_ref = activity_refs.setdefault(run.activity_id, f"a{len(activity_refs) + 1}")
            variant = variant_refs.setdefault((run.activity_id, run.content_sha256), f"v{len(variant_refs) + 1}")
            entries.append({"ref": f"r{index}", "run_id": str(run.pk), "activity_id": str(run.activity_id),
                "activity_ref": activity_ref, "content_variant": variant, "content_revision": run.content_revision, "objective": adaptation.learning_objective,
                "format": adaptation.activity_type, "supports": adaptation.supports, "metrics": run_metrics(run)})
        flags["single_run"] = len(entries) == 1
        report.refresh_from_db()  # La evidencia pudo acortar la caducidad.
        report.evidence_snapshot = {"runs": entries, "projection": _projection(entries, flags)}
        report.save(update_fields=["evidence_snapshot"])
        return report


def provider_projection(report):
    return deepcopy(report.evidence_snapshot["projection"])
