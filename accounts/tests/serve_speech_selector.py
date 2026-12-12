"""Servidor local del fixture de regresión DOM; solo expone estos cuatro recursos.

Ejecutar: .venv-senadis/Scripts/python.exe accounts/tests/serve_speech_selector.py
Abrir http://127.0.0.1:8001/ y pulsar Ejecutar pruebas. No usa base de datos ni voz real.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        assets = {
            "/": ("accounts/tests/speech-selector.browser.html", "text/html; charset=utf-8"),
            "/speech-selector.js": ("accounts/static/accounts/speech-selector.js", "text/javascript"),
            "/tutorial.css": ("accounts/static/accounts/tutorial.css", "text/css"),
            "/speech-selector.css": ("accounts/static/accounts/speech-selector.css", "text/css"),
        }
        if self.path not in assets:
            self.send_error(404); return
        file, mime = assets[self.path]
        content = (ROOT / file).read_text(encoding="utf-8")
        if self.path == "/":
            for marker, name in (("__PICKER__", "speech_picker"), ("__TOOLS__", "speech_selector")):
                content = content.replace(marker, (ROOT / f"templates/accounts/{name}.html").read_text(encoding="utf-8"))
            intro = (ROOT / "templates/accounts/tutorial_intro.html").read_text(encoding="utf-8")
            content = content.replace("__INTRO__", intro.split('<div id="tutorial-intro-request"')[0])
        content = content.replace('{% include "accounts/tutorial_button.html" %}', "")
        data = content.encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(data)

if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8001), Handler) as server:
        server.serve_forever()
