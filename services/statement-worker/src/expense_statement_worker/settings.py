from __future__ import annotations

import os
from dataclasses import dataclass

from expense_processor_db.connection import database_url_from_env
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


@dataclass(frozen=True)
class Settings:
    kafka_bootstrap_servers: str
    statement_uploads_topic: str
    dead_letter_topic: str
    consumer_group: str
    s3_bucket: str
    s3_endpoint_url: str
    s3_access_key: str
    s3_secret_key: str
    engine: Engine


settings = Settings(
    kafka_bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092"),
    statement_uploads_topic=os.getenv("STATEMENT_UPLOADS_TOPIC", "statement-uploads"),
    dead_letter_topic=os.getenv("STATEMENT_UPLOADS_DLQ_TOPIC", "statement-uploads-dlq"),
    consumer_group=os.getenv("STATEMENT_WORKER_GROUP", "statement-worker"),
    s3_bucket=os.getenv("S3_BUCKET", "statements"),
    s3_endpoint_url=os.getenv("S3_ENDPOINT_URL", "http://localhost:8333"),
    s3_access_key=os.getenv("SEAWEEDFS_ACCESS_KEY", "expense_processor"),
    s3_secret_key=os.getenv("SEAWEEDFS_SECRET_KEY", "expense_processor_local"),
    engine=create_engine(database_url_from_env()),
)
