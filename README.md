# Expense Processor

Python application monorepo for the bank statement pipeline. Services are independent workspace members; shared database models and event contracts live in packages.

## Local setup

Install `uv`, then sync all workspace members into the shared virtual environment:

```sh
test -f .env || cp .env.example .env
uv sync --all-packages
docker compose up -d
```

Run the API:

```sh
uv run --package expense-processor-api expense-api
```

The API health endpoint is at `http://localhost:8000/health`. The statement worker is scaffolded as a separate service; its event transport and processing loop are not implemented yet.

## Database

SQLAlchemy models live in `packages/database/src/expense_processor_db/models.py`. Alembic configuration and revisions live beside them in `packages/database/migrations/`.

Create and apply the first schema migration after PostgreSQL is running:

```sh
uv run --package expense-processor-db alembic -c packages/database/alembic.ini revision --autogenerate -m "initial schema"
uv run --package expense-processor-db alembic -c packages/database/alembic.ini upgrade head
```

Compose uses PostgreSQL 18 with pgvector. Its init script enables the vector extension on a new data volume. If the volume was initialized before this image change, run `CREATE EXTENSION IF NOT EXISTS vector;` once in a SQL editor such as DBeaver.

For DBeaver, use host `localhost`, port `5434`, and the database, username, and password from `.env`.
