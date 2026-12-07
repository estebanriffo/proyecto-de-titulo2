from accounts.access import can_manage_accounts
from activities.access import can_publish

from .models import ActivityAdaptation, AdaptationSource


def visible_sources(user):
    sources = AdaptationSource.objects.all()
    if not can_publish(user):
        return sources.none()
    if can_manage_accounts(user):
        return sources
    return sources.filter(owner=user)


def visible_adaptations(user):
    adaptations = ActivityAdaptation.objects.all()
    if not can_publish(user):
        return adaptations.none()
    if can_manage_accounts(user):
        return adaptations
    return adaptations.filter(owner=user)
