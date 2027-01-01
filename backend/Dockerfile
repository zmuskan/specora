ARG PYTHON_IMAGE=python:3.13-slim

FROM ${PYTHON_IMAGE} AS build
RUN pip install --no-cache-dir "uv>=0.9,<1"
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /srv/backend
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-default-groups
COPY app ./app
# The pinned embedding model is part of the image, so nothing is downloaded when the API starts.
RUN .venv/bin/python -c "from app.core.config import Settings; from app.services.retrieval.embeddings import download_model; s = Settings(); download_model(s.embedding_model, s.embedding_revision, '/srv/models')" && chmod -R a+rX /srv/models

FROM ${PYTHON_IMAGE}
RUN useradd --system --uid 10001 specora
WORKDIR /srv/backend
COPY --from=build /srv/backend/.venv ./.venv
COPY --from=build /srv/models /srv/models
COPY app ./app
COPY migrations ./migrations
COPY scripts ./scripts
COPY alembic.ini ./
ENV PATH=/srv/backend/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    APP_ENV=production MODEL_CACHE_DIR=/srv/models HF_HUB_OFFLINE=1 PORT=8000
USER specora
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD python -c "import os,urllib.request as r; r.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/health', timeout=4)"
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --no-access-log"]
