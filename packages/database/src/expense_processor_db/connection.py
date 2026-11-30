import os

from sqlalchemy import URL


def database_url_from_env() -> URL:
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "expense_processor"),
        password=os.getenv("POSTGRES_PASSWORD", "expense_processor"),
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5434")),
        database=os.getenv("POSTGRES_DB", "expense_processor"),
    )
