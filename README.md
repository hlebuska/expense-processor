# Expense Processor

Python application monorepo for the bank statement pipeline. One API handles HTTP requests; background workers process statements. Shared database models and event contracts live in packages.

## Local setup

Install `uv`, then sync the workspace and start storage and PostgreSQL:

```sh
test -f .env || cp .env.example .env
uv sync --all-packages
docker compose up -d postgres seaweedfs
```

Set `JWT_SECRET` in `.env` to a random value before starting the API (for example, generate one with `openssl rand -base64 32`).

Apply the database migration, then start the API:

```sh
uv run --package expense-processor-db alembic -c packages/database/alembic.ini upgrade head
docker compose up -d --build api
```

The API is available at `http://localhost:8000`. Upload endpoints require the bearer access token returned by `/auth/login` or `/auth/register`; upload status is visible only to its owner. The API stores uploaded PDFs in SeaweedFS and records each upload as `awaiting_queue` in PostgreSQL, then marks it `queued` once Kafka acknowledges its event. The parser worker and queue consumption are not implemented yet.

The API allows the local Vite origins `http://localhost:5173` and `http://127.0.0.1:5173` by default. Set `CORS_ALLOWED_ORIGINS` in `.env` to a comma-separated list of exact frontend origins when deploying. The frontend reads its API URL from `apps/web/.env` (`VITE_API_BASE_URL`); copy `apps/web/.env.example` to get started.

## Web app

The Vue 3 and Vite frontend lives in `apps/web`. Start it with:

```sh
cd apps/web
npm install
npm run dev
```

It uses shadcn-vue, Tailwind CSS, and the theme tokens in `apps/web/src/style.css`.

Compose also runs SeaweedFS with a persistent volume. Its S3 endpoint is `http://localhost:8333` on the host and `http://seaweedfs:8333` inside Compose. Set `SEAWEEDFS_ACCESS_KEY` and `SEAWEEDFS_SECRET_KEY` in `.env` to replace the local defaults. Create the private bucket once with `printf 's3.bucket.create -name statements\n' | docker compose exec -T seaweedfs weed shell -master=localhost:9333 -filer=localhost:8888`.

The `statement_uploads` row owns the SeaweedFS object key, hash, and queue status. `statements.upload_id` links a document to its statement once user and bank details are available.

Upload a PDF with `curl -H "Authorization: Bearer $ACCESS_TOKEN" -F "file=@statement.pdf" http://localhost:8000/uploads`. The response contains an `upload_id` and the current upload status. Check it at `/uploads/{upload_id}` with the same bearer token.

## PDF parser

Drop a PDF into `services/statement-worker/input/`, then pass its filename to the parser:

```sh
uv sync --all-packages
uv run --package expense-statement-worker parse-statement "statement.pdf" "gold_statement.pdf" "Выписка.pdf"
```

The parser maps recognized Alatau, Kaspi, and Freedom transaction tables to JSON Lines files in `services/statement-worker/output/`. Each line is a transaction object with `transaction_datetime`, signed `amount`, `currency` (currently hardcoded to `KZT`), `operation_type`, and `details`. Running it again replaces the output file. Git ignores the input PDFs and generated reports.

## Python type checking

Run Ruff and Pyright across the Python workspace with:

```sh
uv run ruff check .
uv run ruff format --check .
uv run pyright
```

The project hook runs Ruff and Pyright after a Python file is edited in Codex.

## Database

SQLAlchemy models live in `packages/database/src/expense_processor_db/models.py`. Alembic configuration and revisions live beside them in `packages/database/migrations/`.

After PostgreSQL is running, generate the initial migration and review the generated file in `packages/database/migrations/versions/`:

```sh
uv run --package expense-processor-db alembic -c packages/database/alembic.ini revision --autogenerate -m "initial schema"
```

If this is an existing database volume created before pgvector was added, first run `CREATE EXTENSION IF NOT EXISTS vector;` in DBeaver. Then apply the reviewed migration:

```sh
uv run --package expense-processor-db alembic -c packages/database/alembic.ini upgrade head
```

Compose uses PostgreSQL 18 with pgvector and enables the vector extension when initializing a new data volume.

For DBeaver, use host `localhost`, port `5434`, and the database, username, and password from `.env`.
