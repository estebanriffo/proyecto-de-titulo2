from django.core.management.base import BaseCommand
from django.utils import timezone

from support.models import SupportSubmission


class Command(BaseCommand):
    help = "Consulta metadatos de soporte vencidos; --apply los elimina por lotes. Nunca procesa correos."

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--dry-run", action="store_true")
        group.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        cutoff = timezone.now()
        expired = SupportSubmission.objects.filter(expires_at__lte=cutoff)
        if not options["apply"]:
            self.stdout.write(f"Metadatos de soporte vencidos: {expired.count()}. Sin cambios.")
            return
        deleted = 0
        while keys := list(expired.values_list("pk", flat=True)[:200]):
            count, _ = SupportSubmission.objects.filter(pk__in=keys, expires_at__lte=cutoff).delete()
            deleted += count
        self.stdout.write(f"Metadatos de soporte eliminados: {deleted}.")
