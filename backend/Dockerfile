# syntax=docker/dockerfile:1
# MedAtlas 3D backend (FastAPI). Build from the repository root:
#   docker build -f backend/Dockerfile -t medatlas-backend .
# The layout under /srv/medatlas mirrors the repository, so default paths (seeds, knowledge
# base, model manifests) work unchanged.

FROM python:3.12-slim-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /srv/medatlas/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev --no-install-project

FROM python:3.12-slim-bookworm
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APP_ENV=production \
    PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus
RUN useradd --system --uid 10001 --user-group --home-dir /srv/medatlas --no-create-home medatlas
COPY --from=build /opt/venv /opt/venv
WORKDIR /srv/medatlas/backend
COPY backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY backend/app ./app
COPY backend/seeds ./seeds
COPY --chmod=0755 backend/docker/start.sh /usr/local/bin/medatlas-start
# Reference sections for the knowledge base and model manifests for the one-time seed.
COPY knowledge-base/grays1918 /srv/medatlas/knowledge-base/grays1918
COPY frontend/public/models /srv/medatlas/frontend/public/models
USER medatlas
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)"
CMD ["medatlas-start"]
