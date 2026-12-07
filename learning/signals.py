from django.core.exceptions import ValidationError
from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from .models import LearningAnalysis


@receiver(m2m_changed, sender=LearningAnalysis.source_runs.through)
def protect_analysis_evidence(sender, action, **kwargs):
    if action in ("pre_add", "pre_remove", "pre_clear"):
        raise ValidationError("Prepara la evidencia mediante LearningAnalysisEvidence antes de fijar la instantánea.")
