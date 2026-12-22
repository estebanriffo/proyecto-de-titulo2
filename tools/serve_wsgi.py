"""Servidor local: procesos WSGI independientes detrás de una entrada HTTP."""
import argparse
import importlib
import json
import logging
import multiprocessing
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


class QueueWarningFilter(logging.Filter):
    """Conserva errores y limita avisos de cola a uno cada cinco segundos."""
    def __init__(self):
        super().__init__()
        self.next_warning = 0
        self.lock = threading.Lock()

    def filter(self, record):
        if record.levelno >= logging.ERROR:
            return True
        with self.lock:
            now = time.monotonic()
            if now < self.next_warning:
                return False
            self.next_warning = now + 5
            return True


def worker(port, application_path, threads, connection_age, ready):
    # El padre gestiona Ctrl+C y retira todos sus procesos hijos.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    from waitress import create_server
    module_name, attribute = application_path.rsplit(".", 1)
    application = getattr(importlib.import_module(module_name), attribute)
    if connection_age is not None:
        from django.conf import settings
        from django.db import connections
        database = settings.DATABASES["default"]
        if connection_age and database.get("OPTIONS", {}).get("pool"):
            raise ValueError("Con un pool de base de datos usa --connection-age 0.")
        connections.close_all()
        database["CONN_MAX_AGE"] = connection_age
        database["CONN_HEALTH_CHECKS"] = connection_age > 0
    logging.getLogger("waitress.queue").addFilter(QueueWarningFilter())
    server = create_server(application, host="127.0.0.1", port=port, threads=threads,
        connection_limit=250, backlog=256)
    ready.send(True)
    ready.close()
    server.run()


def proxy_configuration(port, backend_ports):
    return {"admin": {"disabled": True}, "logging": {"logs": {"default": {"level": "WARN"}}},
        "apps": {"http": {"servers": {"local": {"listen": [f"127.0.0.1:{port}"],
            "automatic_https": {"disable": True}, "routes": [{"handle": [{
                "handler": "reverse_proxy", "upstreams": [{"dial": f"127.0.0.1:{p}"} for p in backend_ports],
                "load_balancing": {"selection_policy": {"policy": "least_conn"}},
            }]}]}}}}}


def proxy_notices(stream):
    # No copiar URI, cabeceras, cookies ni otros campos de petición del proxy.
    next_notice = 0
    for line in stream:
        try:
            level = json.loads(line).get("level", "error")
        except (ValueError, AttributeError):
            level = "error"
        if level in {"warn", "error", "fatal", "panic"} and time.monotonic() >= next_notice:
            print("Entrada HTTP local: se detectó un aviso o fallo del proxy.", file=sys.stderr, flush=True)
            next_notice = time.monotonic() + 5


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--application", default="config.local_wsgi.application")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    parser.add_argument("--threads", type=int, choices=range(1, 17), default=4)
    parser.add_argument("--connection-age", type=int, default=None,
        help="Reutilización de conexiones en segundos; omitido conserva la configuración.")
    parser.add_argument("--backend-port", type=int, default=8101)
    parser.add_argument("--proxy", type=Path, default=ROOT / "private/tools/caddy/caddy.exe")
    args = parser.parse_args()
    if args.workers * args.threads > 64 or not 1 <= args.port <= 65535:
        parser.error("Usa un puerto válido y un máximo de 64 tareas de trabajo.")
    if args.connection_age is not None and not 0 <= args.connection_age <= 3600:
        parser.error("La duración de conexión debe estar entre 0 y 3600 segundos.")
    backend_ports = [args.port] if args.workers == 1 else list(range(args.backend_port, args.backend_port + args.workers))
    if min(backend_ports) < 1 or max(backend_ports) > 65535 or (args.workers > 1 and args.port in backend_ports):
        parser.error("Los puertos internos deben ser válidos y diferentes del puerto de entrada.")
    if args.workers > 1 and not args.proxy.is_file():
        parser.error("Falta Caddy. Ejecuta tools/install_local_proxy.py o indica --proxy.")
    try:
        import waitress  # noqa: F401
    except ImportError:
        parser.error("Instala las dependencias opcionales de requirements-wsgi.txt.")
    # Comprobar también la entrada antes de crear hijos: otro servicio no debe
    # confundirse con un proxy nuestro que todavía está arrancando.
    for port in {args.port, *backend_ports}:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                    probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                probe.bind(("127.0.0.1", port))
        except OSError:
            parser.error(f"El puerto local {port} no está disponible. No se inicia el servidor.")
    context = multiprocessing.get_context("spawn")
    processes = []
    receivers = []
    proxy = None
    (ROOT / "private").mkdir(exist_ok=True)
    temporary = tempfile.TemporaryDirectory(prefix="wsgi-", dir=ROOT / "private")
    try:
        for backend_port in backend_ports:
            receive, send = context.Pipe(duplex=False)
            receivers.append(receive)
            process = context.Process(target=worker,
                args=(backend_port, args.application, args.threads, args.connection_age, send), daemon=True)
            process.start()
            processes.append(process)
            send.close()
        for ready in receivers:
            if not ready.poll(45):
                raise RuntimeError("Un proceso no completó el inicio del servidor.")
            try:
                started = ready.recv()
            except EOFError:
                raise RuntimeError("Un proceso falló antes de completar el inicio.") from None
            if not started:
                raise RuntimeError("Un proceso no completó el inicio del servidor.")
        if args.workers > 1:
            configuration = Path(temporary.name) / "proxy.json"
            configuration.write_text(json.dumps(proxy_configuration(args.port, backend_ports)), encoding="utf-8")
            proxy_environment = __import__("os").environ.copy()
            proxy_environment.update(XDG_CONFIG_HOME=str(Path(temporary.name) / "config"),
                XDG_DATA_HOME=str(Path(temporary.name) / "data"))
            proxy = subprocess.Popen([str(args.proxy.resolve()), "run", "--config", str(configuration)],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, env=proxy_environment,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            threading.Thread(target=proxy_notices, args=(proxy.stderr,), daemon=True).start()
            deadline = time.monotonic() + 10
            while True:
                if proxy.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError("El proxy local no completó su inicio.")
                try:
                    with socket.create_connection(("127.0.0.1", args.port), timeout=0.25):
                        break
                except OSError:
                    time.sleep(0.1)
        print(f"WSGI local: 127.0.0.1:{args.port}; {args.workers} procesos x {args.threads} hilos", flush=True)
        while all(process.is_alive() for process in processes) and (proxy is None or proxy.poll() is None):
            processes[0].join(timeout=0.5)
        raise RuntimeError("Un proceso terminó; se detiene el conjunto para evitar capacidad incompleta.")
    except KeyboardInterrupt:
        pass
    finally:
        try:
            if proxy is not None and proxy.poll() is None:
                proxy.terminate()
                try:
                    proxy.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proxy.kill()
                    proxy.wait(timeout=5)
        finally:
            for ready in receivers:
                ready.close()
            for process in processes:
                if process.is_alive():
                    process.terminate()
            for process in processes:
                process.join(timeout=5)
                if process.is_alive():
                    process.kill()
                    process.join(timeout=5)
            temporary.cleanup()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
