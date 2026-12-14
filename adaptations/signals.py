from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from .models import AdaptationSourceRepresentation, AdaptationVisualAsset


@receiver(post_delete, sender=AdaptationSourceRepresentation)
@receiver(post_delete, sender=AdaptationVisualAsset)
def remove_private_representation(sender, instance, using, **kwargs):
    if instance.file:
        storage, name = instance.file.storage, instance.file.name
        transaction.on_commit(lambda: storage.delete(name), using=using)
