FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /usr/local/bin/

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --system --create-home mamute
COPY prepare_kokoro.py ./
COPY plans/guided.py plans/kokoro.py ./plans/
# NamedTemporaryFile creates 0600 files. The service only needs read access.
RUN python prepare_kokoro.py && chmod 0644 models/kokoro/*
COPY . .
USER mamute
