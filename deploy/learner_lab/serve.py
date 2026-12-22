"""Un proceso WSGI de la demo. Ejecutar desde la raíz como módulo."""
import argparse
import os


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, choices=(8101, 8102), required=True)
    args = parser.parse_args()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.learner_lab_settings")
    from config.wsgi import application
    from waitress import serve

    serve(application, host="127.0.0.1", port=args.port, threads=8,
          trusted_proxy="127.0.0.1", trusted_proxy_count=1,
          trusted_proxy_headers={"x-forwarded-proto"},
          clear_untrusted_proxy_headers=True, max_request_body_size=160 * 1024 * 1024)


if __name__ == "__main__":
    main()
