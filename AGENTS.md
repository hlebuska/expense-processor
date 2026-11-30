# Project instructions

- Do not add comments to code, including TODO comments, unless the user explicitly asks for them.
- Keep the application as a monolith. Put HTTP endpoints in the main API; only background workers run as separate application services.
- Store exceptions in an `errors.py` module alongside the related `models.py`, `service.py`, and `router.py` modules.
