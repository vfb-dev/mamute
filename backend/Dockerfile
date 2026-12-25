FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /usr/local/bin/

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

ENV PATH="/app/.venv/bin:$PATH"
COPY prepare_kokoro.py ./
COPY plans/guided.py plans/kokoro.py ./plans/
RUN python prepare_kokoro.py
COPY . .
