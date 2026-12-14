import time
from django.core.management.base import BaseCommand
from django.utils import timezone
from adaptations.models import AdaptationSourceRepresentation
from adaptations.services.document_preparation import process_preparation


class Command(BaseCommand):
    help = "Prepara PDF privados pendientes. Sin --once consulta cada 5 segundos."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--limit", type=int, default=10)

    def handle(self, *args, **options):
        from django.core.management.base import CommandError
        if not 1 <= options["limit"] <= 100:
            raise CommandError("Usa un límite entre 1 y 100.")
        while True:
            model = AdaptationSourceRepresentation
            model.objects.filter(status="processing", lease_expires_at__lte=timezone.now()).update(
                status="error", error_code="conversion_interrupted", lease_expires_at=None)
            identifiers = list(model.objects.filter(status="pending").order_by("created_at").values_list("pk", flat=True)[:options["limit"]])
            for identifier in identifiers:
                process_preparation(identifier)
            if options["once"]:
                return
            time.sleep(5)
