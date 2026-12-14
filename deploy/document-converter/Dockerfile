FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends libreoffice-writer fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
ENV HOME=/tmp LANG=C.UTF-8
USER 65534:65534
ENTRYPOINT ["soffice"]
