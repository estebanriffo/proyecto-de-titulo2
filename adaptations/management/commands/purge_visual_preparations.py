from datetime import timedelta
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from adaptations.models import ActivityPreparation,AdaptationVisualAsset


class Command(BaseCommand):
    help="Consulta preparaciones sin borrador y candidatos sin uso de más de 30 días. Borrar exige --apply."

    def add_arguments(self,parser):parser.add_argument("--apply",action="store_true")

    def handle(self,*args,**options):
        cutoff=timezone.now()-timedelta(days=30)
        workspaces=ActivityPreparation.objects.filter(updated_at__lt=cutoff,adaptation__isnull=True)
        candidates=AdaptationVisualAsset.objects.filter(created_at__lt=cutoff,attachments__isnull=True).order_by('-created_at')
        self.stdout.write(f"Preparaciones caducadas: {workspaces.count()}. Candidatos a comprobar: {candidates.count()}.")
        if not options['apply']:
            self.stdout.write("Consulta sin borrado. Usa --apply para retirar solo registros sin referencias.");return
        removed=0
        with transaction.atomic():
            workspaces.select_for_update().delete()
        for identifier in candidates.values_list('pk',flat=True)[:1000]:
            with transaction.atomic():
                item=AdaptationVisualAsset.objects.select_for_update().filter(pk=identifier).first()
                if not item or item.attachments.exists() or AdaptationVisualAsset.objects.filter(parent=item).exists():continue
                if ActivityPreparation.objects.filter(source=item.source,selected_assets__contains=[str(item.pk)]).exists():continue
                item.delete();removed+=1
        self.stdout.write(f"Recursos retirados: {removed}. Originales y publicaciones conservados.")
