from __future__ import annotations

import os
from dataclasses import dataclass

from expense_processor_db.connection import database_url_from_env
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


@dataclass(frozen=True)
class Settings:
    jwt_secret: str
    jwt_access_token_ttl_seconds: int
    jwt_refresh_token_ttl_seconds: int
    s3_bucket: str
    s3_endpoint_url: str
    seaweedfs_access_key: str
    seaweedfs_secret_key: str
    kafka_bootstrap_servers: str
    statement_uploads_topic: str
    engine: Engine


def load_settings() -> Settings:
    jwt_secret = os.getenv("JWT_SECRET")
    if (
        jwt_secret is None
        or len(jwt_secret.encode()) < 32
        or jwt_secret.startswith("replace_with_")
    ):
        raise ValueError("JWT_SECRET must contain at least 32 bytes.")

    jwt_access_token_ttl_seconds = int(os.getenv("JWT_ACCESS_TOKEN_TTL_SECONDS", "900"))
    if jwt_access_token_ttl_seconds <= 0:
        raise ValueError("JWT_ACCESS_TOKEN_TTL_SECONDS must be positive.")

    jwt_refresh_token_ttl_seconds = int(
        os.getenv("JWT_REFRESH_TOKEN_TTL_SECONDS", "2592000")
    )
    if jwt_refresh_token_ttl_seconds <= 0:
        raise ValueError("JWT_REFRESH_TOKEN_TTL_SECONDS must be positive.")

    return Settings(
        jwt_secret=jwt_secret,
        jwt_access_token_ttl_seconds=jwt_access_token_ttl_seconds,
        jwt_refresh_token_ttl_seconds=jwt_refresh_token_ttl_seconds,
        s3_bucket=os.getenv("S3_BUCKET", "statements"),
        s3_endpoint_url=os.getenv("S3_ENDPOINT_URL", "http://localhost:8333"),
        seaweedfs_access_key=os.getenv("SEAWEEDFS_ACCESS_KEY", "expense_processor"),
        seaweedfs_secret_key=os.getenv(
            "SEAWEEDFS_SECRET_KEY", "expense_processor_local"
        ),
        kafka_bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092"),
        statement_uploads_topic=os.getenv(
            "STATEMENT_UPLOADS_TOPIC", "statement-uploads"
        ),
        engine=create_engine(database_url_from_env()),
    )


settings = load_settings()
