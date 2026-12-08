"""Puente controlado de volumen para paquetes habituales y plantillas adaptables."""
import mimetypes
import re
from html import escape
from pathlib import Path

from django.http import FileResponse, HttpResponse

AUDIO_BRIDGE_NAME = "__aamr_audio_bridge.js"


def package_response(path, *, filename, bridge_url):
    if filename == AUDIO_BRIDGE_NAME:
        bridge = Path(__file__).resolve().parent / "static/activities/audio-bridge.js"
        return FileResponse(bridge.open("rb"), content_type="text/javascript")
    if path.suffix.lower() == ".html":
        html = path.read_text(encoding="utf-8-sig")
        script = f'<script src="{escape(bridge_url, quote=True)}"></script>'
        html, count = re.subn(r"(<head\b[^>]*>)", lambda match: match[0]+script,
            html, count=1, flags=re.IGNORECASE)
        if not count:
            html = script+html
        return HttpResponse(html, content_type="text/html; charset=utf-8")
    return FileResponse(path.open("rb"), content_type=mimetypes.guess_type(path.name)[0] or "application/octet-stream")
