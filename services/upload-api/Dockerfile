FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock ./
COPY packages/database/pyproject.toml packages/database/pyproject.toml
COPY packages/database/src packages/database/src
COPY services/upload-api/pyproject.toml services/upload-api/pyproject.toml
COPY services/upload-api/src services/upload-api/src
COPY packages/contracts/pyproject.toml packages/contracts/pyproject.toml
COPY packages/contracts/src packages/contracts/src
COPY services/api/pyproject.toml services/api/pyproject.toml
COPY services/api/src services/api/src
COPY services/statement-worker/pyproject.toml services/statement-worker/pyproject.toml
COPY services/statement-worker/src services/statement-worker/src
RUN uv sync --package expense-processor-upload-api --no-dev

ENV PATH="/app/.venv/bin:$PATH"
CMD ["expense-upload-api"]
