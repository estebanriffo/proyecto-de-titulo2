"""Actualiza el origen HTTPS con la IP pública de esta EC2 mediante IMDSv2.

Instalar una copia propiedad de root antes de ejecutarla desde systemd. No lee
credenciales IAM ni imprime secretos. Se habilita explícitamente en el entorno.
"""
import ipaddress
import os
from pathlib import Path
import stat
import tempfile
from urllib.request import ProxyHandler, Request, build_opener

CONFIGURATION = Path("/etc/aprendo/production.env")
CADDYFILE = Path("/etc/caddy/Caddyfile")


def validate_address(address, hostname):
    parsed = ipaddress.IPv4Address(address)
    if not parsed.is_global:
        raise ValueError("Se necesita la dirección IPv4 pública asignada por EC2.")
    expected = "ec2-" + str(parsed).replace(".", "-") + ".compute-1.amazonaws.com"
    if hostname != expected:
        raise ValueError("El DNS público no corresponde a esta IP de us-east-1.")
    return str(parsed), hostname


def public_address():
    # IMDS es local: no enviar su token a un proxy HTTP del entorno.
    opener = build_opener(ProxyHandler({}))
    token_request = Request("http://169.254.169.254/latest/api/token", method="PUT",
                            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"})
    with opener.open(token_request, timeout=5) as response:
        token = response.read(4096).decode("ascii")
    values = []
    for field in ("public-ipv4", "public-hostname"):
        request = Request("http://169.254.169.254/latest/meta-data/" + field,
                          headers={"X-aws-ec2-metadata-token": token})
        with opener.open(request, timeout=5) as response:
            values.append(response.read(1024).decode("ascii").strip())
    return validate_address(*values)


def update_environment(content, address, hostname):
    address, hostname = validate_address(address, hostname)
    replacements = {"SITE_URL": "https://" + address,
                    "ALLOWED_HOSTS": address + "," + hostname}
    result = []
    for line in content.splitlines():
        key, separator, _ = line.partition("=")
        if separator and key in replacements:
            result.append(key + "=" + replacements[key])
        else:
            result.append(line)
    for key, value in replacements.items():
        if not any(line.startswith(key + "=") for line in result):
            result.append(key + "=" + value)
    return "\n".join(result) + "\n"


def caddy_configuration(address, hostname):
    address, hostname = validate_address(address, hostname)
    return """# Dirección de esta EC2, actualizada al arrancar. Sin registros de acceso.
{
    default_sni %s
}
https://%s {
    tls {
        issuer acme {
            dir https://acme-v02.api.letsencrypt.org/directory
            profile shortlived
        }
    }
    encode zstd gzip
    request_body {
        max_size 160MB
    }
    handle_path /static/* {
        root * /var/www/aprendo/static
        file_server
    }
    handle {
        reverse_proxy 127.0.0.1:8101 127.0.0.1:8102
    }
}
http://%s {
    redir https://%s{uri} permanent
}
""" % (address, address, hostname, address)


def atomic_write(path, content):
    if path.is_symlink():
        raise ValueError("No se sobrescriben configuraciones enlazadas.")
    previous = path.stat()
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".aprendo-", delete=False) as output:
            temporary = Path(output.name)
            os.chmod(temporary, stat.S_IMODE(previous.st_mode))
            os.chown(temporary, previous.st_uid, previous.st_gid)
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def main():
    if os.name != "posix" or os.geteuid() != 0:
        raise SystemExit("Esta herramienta se ejecuta como root solo en la EC2.")
    configuration = CONFIGURATION.read_text(encoding="utf-8")
    enabled = any(line.strip() == "APRENDO_AUTOMATIC_ADDRESS=True"
                  for line in configuration.splitlines())
    if not enabled:
        print("Se conserva el origen configurado manualmente.")
        return
    address, hostname = public_address()
    rendered = caddy_configuration(address, hostname)
    # Ambos destinos ya existen y conservan sus permisos y propietario.
    atomic_write(CADDYFILE, rendered)
    atomic_write(CONFIGURATION, update_environment(configuration, address, hostname))
    print("Origen automático de EC2 configurado: https://" + address)


if __name__ == "__main__":
    main()
