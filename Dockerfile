# Build the existing React product with its locked dependencies.
FROM node:22-bookworm-slim AS frontend-build
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# Install Python runtime dependencies in a separate stage.
FROM python:3.12-slim-bookworm AS python-build
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml README.md ./
COPY app/ app/
COPY mock_provider/ mock_provider/
RUN python -m pip install --prefix=/install '.[database,provider]'

# Small non-root runtime image shared by API, worker, and simulator processes.
FROM python:3.12-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 gosu \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system invoiceguard \
    && useradd --system --gid invoiceguard --home-dir /app invoiceguard \
    && mkdir -p /app/.local \
    && chown -R invoiceguard:invoiceguard /app
COPY --from=python-build /install/ /usr/local/
COPY --chown=invoiceguard:invoiceguard alembic/ alembic/
COPY --chown=invoiceguard:invoiceguard alembic.ini pyproject.toml README.md ./
COPY --chown=invoiceguard:invoiceguard app/ app/
COPY --chown=invoiceguard:invoiceguard mock_provider/ mock_provider/
COPY --chown=invoiceguard:invoiceguard scripts/migrate_with_lock.py scripts/migrate_with_lock.py
COPY --from=frontend-build --chown=invoiceguard:invoiceguard /web/dist/ /app/web/dist/
COPY --chown=root:root scripts/container_entrypoint.sh /usr/local/bin/container-entrypoint
COPY --chown=invoiceguard:invoiceguard scripts/container_api.sh /usr/local/bin/container-api
RUN chmod 0555 /usr/local/bin/container-entrypoint /usr/local/bin/container-api
EXPOSE 8000 8010
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import os,sys,urllib.request; u=os.getenv('HEALTHCHECK_URL'); sys.exit(0) if not u else urllib.request.urlopen(u, timeout=2)"
ENTRYPOINT ["/usr/local/bin/container-entrypoint"]
CMD ["/usr/local/bin/container-api"]
