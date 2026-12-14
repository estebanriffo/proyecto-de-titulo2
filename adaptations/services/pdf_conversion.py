"""Conversión LibreOffice aislada: nunca ejecuta Word/LibreOffice en el host."""
import io
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
from uuid import uuid4

from django.conf import settings
from pypdf import PdfReader, PdfWriter

MAX_PDF_BYTES = 10 * 1024 * 1024


class PreparationFailure(Exception):
    MESSAGES = {
        "converter_unavailable": "No está disponible el conversor aislado. Puedes revisar y completar la extracción textual.",
        "conversion_failed": "No se pudo convertir el Word. Revisa el original o completa su descripción textual.",
        "conversion_timeout": "La conversión superó el tiempo permitido. Reduce el documento o utiliza texto revisado.",
        "pdf_limits": "El PDF debe contener entre 1 y 20 páginas y ocupar hasta 10 MiB. Reduce el material.",
        "pdf_invalid": "El PDF preparado no es válido o contiene elementos activos. No se enviará a Gemini.",
        "permission_revoked": "Ya no tienes autorización para preparar este material.",
        "conversion_interrupted": "La preparación fue interrumpida. Puedes solicitarla nuevamente.",
    }

    def __init__(self, code):
        self.code = code
        super().__init__(self.MESSAGES[code])


def converter_version():
    image = settings.DOCUMENT_CONVERTER_IMAGE
    if not isinstance(image, str) or not re.fullmatch(r"(?:[a-zA-Z0-9][a-zA-Z0-9._:/-]*@)?sha256:[a-f0-9]{64}", image):
        raise PreparationFailure("converter_unavailable")
    if len(image) > 240 or not shutil.which(settings.DOCUMENT_DOCKER_EXECUTABLE):
        raise PreparationFailure("converter_unavailable")
    return "lo-v2:" + image


def validate_pdf(data):
    if not 0 < len(data) <= MAX_PDF_BYTES:
        raise PreparationFailure("pdf_limits")
    if not data.startswith(b"%PDF-"):
        raise PreparationFailure("pdf_invalid")
    try:
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise PreparationFailure("pdf_invalid")
        # No se exponen acciones, adjuntos ni scripts en la descarga privada.
        root = reader.trailer["/Root"]
        if any(key in root for key in ("/OpenAction", "/AA", "/AcroForm", "/Names")):
            raise PreparationFailure("pdf_invalid")
        count = len(reader.pages)
        if not 1 <= count <= 20:
            raise PreparationFailure("pdf_limits")
        for page in reader.pages:
            if "/AA" in page or "/Annots" in page:
                raise PreparationFailure("pdf_invalid")
        return count
    except PreparationFailure:
        raise
    except Exception:
        raise PreparationFailure("pdf_invalid") from None


def convert_docx(source):
    version = converter_version()
    image = version.removeprefix("lo-v2:")
    docker = shutil.which(settings.DOCUMENT_DOCKER_EXECUTABLE)
    name = "aprendo-convert-" + uuid4().hex
    with tempfile.TemporaryDirectory(prefix="aprendo-convert-") as directory:
        root = Path(directory)
        original = root / "material.docx"
        with source.original_file.open("rb") as stream:
            original.write_bytes(stream.read(10 * 1024 * 1024 + 1))
        if hashlib.sha256(original.read_bytes()).hexdigest() != source.sha256:
            raise PreparationFailure("conversion_failed")
        original.chmod(0o444)
        profile = root / "profile"
        (profile / "user").mkdir(parents=True)
        (profile / "user/registrymodifications.xcu").write_text('''<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry"><item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item><item oor:path="/org.openoffice.Office.Writer/Content/Update"><prop oor:name="Link" oor:op="fuse"><value>2</value></prop></item></oor:items>''', encoding="utf-8")
        # El contenedor no monta directorios de salida del host. /out y /profile
        # son tmpfs limitados; solamente se copia el PDF fijo tras terminar.
        command = [docker, "create", "--name", name, "--pull=never", "--network=none", "--read-only",
            "--cap-drop=ALL", "--security-opt=no-new-privileges", "--memory=512m", "--cpus=1", "--pids-limit=64",
            "--ulimit", "fsize=12582912:12582912", "--user=65534:65534",
            "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=128m,mode=1777",
            "--tmpfs", "/out:rw,nosuid,nodev,noexec,size=12m,mode=1777",
            "--tmpfs", "/profile:rw,nosuid,nodev,noexec,size=32m,mode=1777",
            "--mount", f"type=bind,source={original},target=/input/material.docx,readonly",
            "--mount", f"type=bind,source={profile / 'user/registrymodifications.xcu'},target=/seed/config.xcu,readonly",
            "--entrypoint", "/bin/sh", image, "-c",
            "mkdir -p /profile/user && cp /seed/config.xcu /profile/user/registrymodifications.xcu && "
            "soffice -env:UserInstallation=file:///profile --headless --nologo --nodefault --norestore "
            "--convert-to pdf:writer_pdf_Export --outdir /out /input/material.docx && "
            "test -s /out/material.pdf && touch /out/.ready && sleep 120"]
        # La configuración no contiene datos del documento. Solo el archivo de
        # entrada y la configuración se montan, ambos de solo lectura.
        (profile / "user/registrymodifications.xcu").chmod(0o444)
        run = lambda args, timeout, check=True, output=subprocess.DEVNULL: subprocess.run(args, stdin=subprocess.DEVNULL, stdout=output,
            stderr=subprocess.DEVNULL, timeout=timeout, check=check, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            env={**os.environ, "PATH": str(Path(docker).parent) + os.pathsep + os.environ.get("PATH", "")})
        try:
            run(command, 10)
            # tmpfs desaparece al detener el contenedor. Mantenerlo vivo hasta
            # copiar el PDF, sin montar una carpeta de salida del host.
            run([docker, "start", name], 10)
            deadline = time.monotonic() + settings.DOCUMENT_CONVERTER_TIMEOUT
            while True:
                probe = run([docker, "exec", name, "test", "-f", "/out/.ready"], 2, check=False)
                if probe.returncode == 0:
                    break
                if time.monotonic() >= deadline:
                    raise PreparationFailure("conversion_timeout")
                time.sleep(0.25)
            target = root / "material.pdf"
            # El archivador de Docker Desktop no siempre ve los montajes tmpfs.
            # Extraer por stdout acotado mantiene la salida fuera de montajes del host.
            with target.open("wb") as output:
                run([docker, "exec", name, "head", "-c", str(MAX_PDF_BYTES + 1), "/out/material.pdf"], 10, output=output)
            if target.is_symlink() or target.stat().st_size > MAX_PDF_BYTES:
                raise PreparationFailure("pdf_limits")
            data = passive_pdf(target.read_bytes())
            return data, validate_pdf(data)
        except subprocess.TimeoutExpired:
            raise PreparationFailure("conversion_timeout") from None
        except (OSError, subprocess.CalledProcessError):
            raise PreparationFailure("conversion_failed") from None
        finally:
            try:
                run([docker, "rm", "--force", name], 10)
            except (OSError, subprocess.SubprocessError):
                pass


def passive_pdf(data):
    """Conserva las páginas renderizadas, sin navegación ni acciones del exportador.

    LibreOffice añade un OpenAction de navegación incluso a documentos simples.
    El derivado se usa como material visual, sin formularios, enlaces o adjuntos.
    """
    if not 0 < len(data) <= MAX_PDF_BYTES:
        raise PreparationFailure("pdf_limits")
    try:
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise PreparationFailure("pdf_invalid")
        if not 1 <= len(reader.pages) <= 20:
            raise PreparationFailure("pdf_limits")
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page, excluded_keys=["/Annots", "/AA", "/OpenAction"])
        result = io.BytesIO()
        writer.write(result)
        return result.getvalue()
    except PreparationFailure:
        raise
    except Exception:
        raise PreparationFailure("pdf_invalid") from None
