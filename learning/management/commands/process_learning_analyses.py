import time
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from learning.provider import SimulatedLearningProvider
from learning.worker import process_batch
from learning.retention import purge_learning_data
from django.utils import timezone


class Command(BaseCommand):
    help = "Procesa informes pedagógicos pendientes con reserva PostgreSQL compartida."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Procesa un único lote acotado.")
        parser.add_argument("--limit", type=int, default=10)
        parser.add_argument("--simulated", action="store_true", help="Usa el doble de prueba con datos ficticios, si está autorizado por la configuración.")

    def handle(self, *args, **options):
        if not 1 <= options["limit"] <= 100:
            raise CommandError("El lote debe contener entre 1 y 100 solicitudes.")
        if options["simulated"] and not settings.ADAPTATION_ALLOW_SIMULATED_PROVIDER:
            raise CommandError("El proveedor simulado está deshabilitado en esta instalación.")
        provider = SimulatedLearningProvider() if options["simulated"] else None
        next_cleanup = 0
        def maintain_retention():
            nonlocal next_cleanup
            if time.monotonic() >= next_cleanup:
                cleaned = purge_learning_data()
                self.stdout.write(f"Limpieza de retención {timezone.now().isoformat()}: "
                    f"ejecuciones={cleaned['runs']}, informes={cleaned['analyses']}, "
                    f"solicitudes={cleaned['requests']}, otra limpieza en curso={cleaned['busy']}.")
                # Una limpieza omitida por exclusión se vuelve a intentar en el siguiente ciclo.
                next_cleanup = time.monotonic() + (0 if cleaned["busy"] else 3600)
        while True:
            maintain_retention()
            results = process_batch(limit=options["limit"], provider=provider, maintenance=maintain_retention)
            self.stdout.write(f"Solicitudes consultadas: {len(results)}; finalizadas: {results.count('succeeded')}.")
            if options["once"]:
                return
            try:
                time.sleep(settings.LEARNING_ANALYSIS_POLL_SECONDS)
            except KeyboardInterrupt:
                return
