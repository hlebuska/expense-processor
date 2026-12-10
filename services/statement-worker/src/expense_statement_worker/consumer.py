from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from uuid import UUID, uuid4

import boto3
from confluent_kafka import Consumer, KafkaError, KafkaException, Message, Producer
from expense_processor_db.models import (
    Statement,
    StatementUpload,
    Transaction,
)
from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from .parse_pdf import parse_pdf
from .settings import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

s3 = boto3.client(
    "s3",
    endpoint_url=settings.s3_endpoint_url,
    aws_access_key_id=settings.s3_access_key,
    aws_secret_access_key=settings.s3_secret_key,
    region_name="us-east-1",
)


def decode_event(message: Message) -> tuple[UUID, str]:
    value = message.value()
    if value is None:
        raise ValueError("Kafka message has no payload.")
    event = json.loads(value)
    if (
        event.get("event_type") != "statement.uploaded"
        or event.get("event_version") != 1
    ):
        raise ValueError("Unsupported statement upload event.")
    upload_id = UUID(event["upload_id"])
    file_key = event["file_key"]
    if not isinstance(file_key, str) or not file_key or Path(file_key).name != file_key:
        raise ValueError("Invalid upload file key.")
    return upload_id, file_key


def save_result(
    upload_id: UUID,
    records: list[dict[str, str]],
    error: Exception | None,
) -> None:
    with Session(settings.engine) as session, session.begin():
        upload = session.get(StatementUpload, upload_id, with_for_update=True)
        if upload is None:
            raise RuntimeError("Upload disappeared before processing finished.")
        if upload.status == "processed":
            return

        statement = session.scalar(
            select(Statement).where(Statement.upload_id == upload_id)
        )
        if statement is None:
            statement = Statement(
                id=uuid4(),
                upload_id=upload_id,
                user_id=upload.user_id,
            )
            session.add(statement)

        if error is not None:
            statement.error = str(error)[:4000]
            statement.status = upload.status = "failed"
            return

        statement.error = None
        statement.processed_at = datetime.now(UTC)
        statement.status = upload.status = "processed"
        if records:
            rows = [
                {
                    "statement_id": statement.id,
                    "account_id": None,
                    "booked_at": datetime.fromisoformat(
                        record["transaction_datetime"]
                    ).date(),
                    "amount": Decimal(record["amount"]),
                    "currency": record["currency"],
                    "description_raw": record["details"] or record["operation_type"],
                }
                for record in records
            ]
            session.flush()
            session.execute(insert(Transaction), rows)


def publish_dead_letter(message: Message, error: Exception, attempts: int) -> None:
    producer = Producer({"bootstrap.servers": settings.kafka_bootstrap_servers})
    headers = dict(message.headers() or [])
    headers.update({"failure": str(error)[:4000], "attempts": str(attempts)})
    delivery_errors = []

    def on_delivery(error: KafkaError | None, delivered: Message) -> None:
        if error is not None:
            delivery_errors.append(error)

    producer.produce(
        settings.dead_letter_topic,
        key=message.key(),
        value=message.value(),
        headers=list(headers.items()),
        on_delivery=on_delivery,
    )
    remaining = producer.flush(10)
    if remaining or delivery_errors:
        raise TimeoutError("Timed out publishing dead-letter event.")


def process_message(message: Message, upload_id: UUID, file_key: str) -> None:
    with Session(settings.engine) as session, session.begin():
        upload = session.get(StatementUpload, upload_id, with_for_update=True)
        if upload is not None:
            if upload.status == "processed":
                return
            upload.status = "processing"

    if upload is None:
        publish_dead_letter(
            message, ValueError(f"Upload {upload_id} does not exist."), 0
        )
        return

    try:
        with BytesIO() as source:
            s3.download_fileobj(settings.s3_bucket, file_key, source)
            source.seek(0)
            records = parse_pdf(source)
    except Exception as exc:
        logger.exception("Could not import upload %s", upload_id)
        save_result(upload_id, [], exc)
        publish_dead_letter(message, exc, 1)
        return

    save_result(upload_id, records, None)


def main() -> None:
    consumer = Consumer(
        {
            "bootstrap.servers": settings.kafka_bootstrap_servers,
            "group.id": settings.consumer_group,
            "enable.auto.commit": False,
            "enable.auto.offset.store": False,
            "auto.offset.reset": "earliest",
            "max.poll.interval.ms": 900000,
        }
    )
    consumer.subscribe([settings.statement_uploads_topic])
    logger.info("Consuming topic %s", settings.statement_uploads_topic)
    try:
        while True:
            message = consumer.poll(1.0)
            if message is None:
                continue

            error = message.error()

            if error is not None:
                if error.code() == KafkaError._PARTITION_EOF:
                    continue
                raise KafkaException(error)
            try:
                upload_id, file_key = decode_event(message)
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                publish_dead_letter(message, exc, 0)
            else:
                process_message(message, upload_id, file_key)
            consumer.commit(message=message, asynchronous=False)
    finally:
        consumer.close()


if __name__ == "__main__":
    main()
