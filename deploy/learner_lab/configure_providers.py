"""Configuración interactiva privada de proveedores para la demo adulta en EC2.

Instalar una copia propiedad de root fuera del checkout. No acepta claves como
argumentos ni las imprime; solicita su entrada en una terminal con eco desactivado.
"""
import getpass
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import warnings

CONFIGURATION = Path("/etc/aprendo/production.env")


def validate_key(value, prefix=None):
    pattern = r"[A-Za-z0-9_-]{20,256}" if prefix == "re_" else r"[A-Za-z0-9_.-]{20,256}"
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError("La clave debe contener solo su valor, sin espacios ni nombre de variable.")
    prefixes = (prefix,) if isinstance(prefix, str) else prefix
    if prefixes is not None and not value.startswith(prefixes):
        raise ValueError("La clave de este proveedor debe empezar por " + " o ".join(prefixes) + ".")
    return value


def read_key(label, prefix):
    hint = prefix if isinstance(prefix, str) else " o ".join(prefix)
    while True:
        try:
            return validate_key(getpass.getpass(label + " (empieza por " + hint + ", entrada oculta): "), prefix)
        except ValueError as error:
            print(str(error) + " Vuelve a pegarla en este mismo paso.")


def update_configuration(content, resend_key, gemini_key):
    changes = {
        "EMAIL_BACKEND": "accounts.backends.resend.EmailBackend",
        "RESEND_API_KEY": validate_key(resend_key, "re_"),
        "DEFAULT_FROM_EMAIL": "Aprendo a mi Ritmo <onboarding@resend.dev>",
        "SUPPORT_TO_EMAIL": "estebanalejandro.riffo.lara@gmail.com",
        "GEMINI_ENABLED": "True",
        "GEMINI_BACKEND": "developer",
        "GEMINI_MODEL": "gemini-3.5-flash",
        "GEMINI_API_KEY": validate_key(gemini_key, ("AIza", "AQ.")),
        "GEMINI_THINKING_LEVEL": "low",
        "GEMINI_ANALYSIS_THINKING_LEVEL": "minimal",
        "ADAPTATION_ALLOW_SIMULATED_PROVIDER": "False",
    }
    lines = []
    replaced = set()
    for line in content.splitlines():
        key, separator, _ = line.partition("=")
        if separator and key.strip() in changes:
            key = key.strip()
            if key not in replaced:
                lines.append(key + "=" + changes[key])
                replaced.add(key)
        else:
            lines.append(line)
    lines.extend(key + "=" + value for key, value in changes.items() if key not in replaced)
    return "\n".join(lines) + "\n"


def main():
    if os.name != "posix" or os.geteuid() != 0:
        raise SystemExit("Ejecutar como root solo en la instancia EC2.")
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise SystemExit("Se necesita una terminal interactiva; no se admiten claves por pipe.")
    if CONFIGURATION.is_symlink():
        raise SystemExit("No se modifica un archivo de entorno enlazado.")
    previous = CONFIGURATION.stat()
    if previous.st_uid != 0 or stat.S_IMODE(previous.st_mode) != 0o640:
        raise SystemExit("El entorno debe pertenecer a root y tener permisos 0640.")
    original = CONFIGURATION.read_text(encoding="utf-8")
    print("Configuración de Resend y Gemini para pruebas adultas con datos ficticios.")
    print("Pega solo cada valor. La entrada no se mostrará. Ctrl+C cancela sin guardar.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        resend_key = read_key("RESEND_API_KEY", "re_")
        gemini_key = read_key("GEMINI_API_KEY", ("AIza", "AQ."))
    updated = update_configuration(original, resend_key, gemini_key)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=CONFIGURATION.parent,
                                         prefix=".providers-", delete=False) as output:
            temporary = Path(output.name)
            os.chmod(temporary, 0o640)
            os.chown(temporary, previous.st_uid, previous.st_gid)
            output.write(updated)
            output.flush()
            os.fsync(output.fileno())
        # No sobrescribir una actualización concurrente de la dirección o del entorno.
        if CONFIGURATION.is_symlink() or CONFIGURATION.read_text(encoding="utf-8") != original:
            raise ValueError("El entorno cambió durante la entrada. Vuelve a ejecutar la configuración.")
        temporary.replace(CONFIGURATION)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    print("Proveedores guardados en el entorno privado. Falta validar y reiniciar los servicios.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, getpass.GetPassWarning) as error:
        raise SystemExit(str(error)) from None
    except (KeyboardInterrupt, EOFError):
        raise SystemExit("Configuración cancelada.") from None
