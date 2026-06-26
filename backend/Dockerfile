FROM python:3.12-slim AS build

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src/ src/
RUN uv sync --frozen --no-dev


FROM python:3.12-slim

WORKDIR /app

RUN groupadd --system app && useradd --system --gid app app

COPY --from=build --chown=app:app /app /app

ENV PATH="/app/.venv/bin:$PATH"
ENV PDF_EDITOR_UPLOAD_DIR=/data/uploads
ENV PDF_EDITOR_SESSION_TTL_SECONDS=3600
ENV PDF_EDITOR_MAX_UPLOAD_SIZE_MB=100

RUN mkdir -p /data/uploads && chown app:app /data/uploads
VOLUME /data/uploads

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/docs')"]

CMD ["uvicorn", "pdf_editor.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
