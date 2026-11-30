# Project instructions

- Do not add comments to code, including TODO comments, unless the user explicitly asks for them.
- Keep the application as a monolith. Put HTTP endpoints in the main API; only background workers run as separate application services.
- Store exceptions in an `error.py` module alongside the related `models.py`, `service.py`, and `router.py` modules.
- After changing application code, configuration, or dependencies, run `docker compose up -d --build` for the affected services so the local stack uses the updates.
- After adding a database migration, apply it to the local database with the documented Alembic upgrade command.
