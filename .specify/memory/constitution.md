<!--
Sync Impact Report
Version change: Unversioned scaffold → 1.0.0 (initial ratification)
Principles established:
- I. Modular Monolith and Background Workers
- II. Small Changes and Local Conventions
- III. Ownership and Financial Data
- IV. Durable Statement Processing
- V. Verification Proportional to the Change
Sections established: Technology Stack, Development Workflow, Governance
Sections removed: None
Follow-up TODOs: None
Remove this report before committing the constitution.
-->

# Expense Processor Constitution

## Core Principles

### I. Modular Monolith and Background Workers

All application HTTP endpoints MUST live in the main FastAPI application in `services/api`.
Only background workers may run as separate application services. The statement worker in
`services/statement-worker` processes PDFs and imports transactions. Shared persistence models
belong in `packages/database`. Shared event contracts belong in `packages/contracts` when
extracted for reuse by the publisher and consumer.

### II. Small Changes and Local Conventions

Changes MUST be the smallest safe patch that solves the stated problem. Reuse existing code and
preserve public behavior outside the requested change. In API feature packages, place HTTP
handling in `router.py`, request and response models in `models.py`, and business and database
operations in `service.py`. Define feature exceptions in the adjacent `error.py`. Add code
comments, including TODO comments, only when the user explicitly requests them.

In `apps/web`, API services MUST be classes that export a shared instance. Reuse existing UI
components first, add a suitable shadcn-vue component when needed, and write a custom component
only when shadcn-vue has no suitable component. Use the existing theme tokens.

### III. Ownership and Financial Data

Upload and transaction endpoints MUST authenticate through the API's bearer-token dependency
and scope reads and writes to the authenticated owner. Keep statement objects in the private
S3-compatible bucket and load secrets from environment configuration. Preserve decimal precision
in stored amounts and maintain decimal values through backend calculations.

### IV. Durable Statement Processing

The upload record and its pending Kafka outbox event MUST be persisted in the same database
transaction. Mark an upload queued only after Kafka acknowledges publication. The worker MUST
commit Kafka offsets only after processing has been persisted, a completed upload has been
recognized on redelivery, or the dead-letter event has been published successfully. Redelivering
a completed upload MUST leave its imported transactions unchanged.

### V. Verification Proportional to the Change

Run the documented checks for each affected part of the application when feasible. Use focused
smoke checks for changed behavior, exercising relevant failure paths as well as the successful
flow. For example, verify owner isolation for changes to authenticated endpoints and check
redelivery or failure handling for changes to statement processing. Record the checks run,
their results, and any checks that could not be run.

## Technology Stack

- Backend uses the Python 3.11+ `uv` workspace, FastAPI, Pydantic, and SQLAlchemy 2.
- Local infrastructure uses Docker Compose, PostgreSQL 18 with pgvector, Alembic, Kafka, and
  SeaweedFS through its S3 interface. The worker uses pdfplumber for statement parsing.
- The web app uses Vue 3 with TypeScript and Vite, Vue Router for navigation, TanStack Vue Query
  for server state, and shadcn-vue with Tailwind CSS for UI.

## Development Workflow

- For Python changes, run `uv run ruff check .`, `uv run ruff format --check .`, and
  `uv run pyright`. For web changes, run `npm run build` from `apps/web` to type-check and build.
- Keep SQLAlchemy schema changes and their Alembic revisions together. Review generated revisions
  and apply new migrations to the local database with
  `uv run --package expense-processor-db alembic -c packages/database/alembic.ini upgrade head`.
- After changing application code, configuration, or dependencies, run
  `docker compose up -d --build` for the affected services to verify against the updated local
  stack.
- Review feature plans and pull requests against the applicable principles. Record verification
  results with the change so reviewers can see which behavior and failure paths were checked.

## Governance

Use this constitution when planning, implementing, and reviewing changes. The applicable
`AGENTS.md` files and `README.md` provide the repository's detailed conventions and commands.
If a change requires an exception to a principle, document the reason and scope in the plan
or pull request and obtain maintainer approval before merging.

Propose amendments in a reviewed change that explains the rationale, affected principles, and
any migration or rollout needed. Update the version and last-amended date when ratifying an
amendment. Use a major version for backward-incompatible rules or removed principles, a minor
version for new or materially expanded guidance, and a patch version for clarifications that
preserve the rules.

**Version**: 1.0.0 | **Ratified**: 2026-12-11 | **Last Amended**: 2026-12-11
