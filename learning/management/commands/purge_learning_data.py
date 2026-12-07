from django.core.management.base import BaseCommand, CommandError
from learning.retention import purge_learning_data


class Command(BaseCommand):
    help = "Elimina resultados vencidos, informes dependientes y solicitudes asociadas."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Cuenta los datos vencidos sin borrarlos.")
        parser.add_argument("--batch-size", type=int, default=200)

    def handle(self, *args, **options):
        if not 1 <= options["batch_size"] <= 1000:
            raise CommandError("El lote debe contener entre 1 y 1000 ejecuciones.")
        result = purge_learning_data(batch_size=options["batch_size"], dry_run=options["dry_run"])
        prefix = "Se eliminarían" if options["dry_run"] else "Eliminados"
        self.stdout.write(f"{prefix}: ejecuciones={result['runs']}, eventos={result['events']}, "
            f"informes={result['analyses']}, solicitudes={result['requests']}, claves de inicio={result['start_requests']}.")
        if result["busy"]:
            self.stdout.write("Otra limpieza está en curso; repetir en la siguiente ejecución.")
