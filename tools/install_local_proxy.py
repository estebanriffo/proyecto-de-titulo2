"""Descarga explícita del proxy local fijado y verificado; no inicia servicios."""
import hashlib
import hmac
import io
import json
import urllib.request
import zipfile
from pathlib import Path

VERSION = "2.11.9"
SHA512 = "98753d5d42650383d00619ac70917a217141f9e92314185bf6c1b8b439cfcfdf8393da0ebb4675c8cb3b23d29a19aabe99dc5aca64fa1bfc3a1ba22509b06871"
URL = f"https://github.com/caddyserver/caddy/releases/download/v{VERSION}/caddy_{VERSION}_windows_amd64.zip"


def main():
    request = urllib.request.Request(URL, headers={"User-Agent": "Aprendo-local-proxy"})
    with urllib.request.urlopen(request, timeout=60) as response:
        archive = response.read()
    digest = hashlib.sha512(archive).hexdigest()
    if not hmac.compare_digest(digest, SHA512):
        raise RuntimeError("El archivo no coincide con la huella SHA-512 esperada; no se instala.")
    target = Path(__file__).resolve().parent.parent / "private/tools/caddy"
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        binary = zipped.read("caddy.exe")
    (target / "caddy.exe").write_bytes(binary)
    (target / "verification.json").write_text(json.dumps({"version": VERSION,
        "source": URL, "archive_sha512": digest}, indent=2), encoding="utf-8")
    print(f"Caddy {VERSION} verificado e instalado para ejecución local.")


if __name__ == "__main__":
    main()
