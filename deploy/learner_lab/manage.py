"""Comandos administrativos con el archivo externo de la instancia."""
import os
from pathlib import Path
import sys

import environ


def main():
    configuration = Path("/etc/aprendo/production.env")
    if not configuration.is_file():
        raise SystemExit("Falta /etc/aprendo/production.env; configura primero la instancia.")
    environ.Env.read_env(configuration, overwrite=True)
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.learner_lab_settings"
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
