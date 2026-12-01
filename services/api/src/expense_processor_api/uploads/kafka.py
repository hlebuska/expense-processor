from __future__ import annotations

import json
from concurrent.futures import Future
from datetime import UTC, datetime
from time import monotonic
from uuid import UUID

from confluent_kafka import KafkaError, Message, Producer
from expense_processor_db.models import OutboxEvent, StatementUpload
from sqlalchemy import update
from sqlalchemy.orm import Session

from ..config import settings

producer = Producer({"bootstrap.servers": settings.kafka_bootstrap_servers})


def publish_outbox_event(event_id: UUID) -> None:
    with Session(settings.engine) as session:
        event = session.get(OutboxEvent, event_id)
        if event is None or event.status != "pending":
            return
        topic = event.topic
        message_key = event.message_key
        payload = json.dumps(event.payload)

    delivery: Future[KafkaError | None] = Future()

    def on_delivery(error: KafkaError | None, message: Message) -> None:
        delivery.set_result(error)

    producer.produce(
        topic,
        key=message_key,
        value=payload,
        headers={"event_id": str(event_id)},
        on_delivery=on_delivery,
    )
    deadline = monotonic() + 10
    while not delivery.done():
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TimeoutError("Kafka delivery timed out.")
        producer.poll(min(remaining, 0.1))
    error = delivery.result()
    if error is not None:
        raise RuntimeError(str(error))

    with Session(settings.engine) as session:
        event = session.get(OutboxEvent, event_id)
        if event is not None and event.status == "pending":
            event.status = "published"
            event.published_at = datetime.now(UTC)
            session.execute(
                update(StatementUpload)
                .where(
                    StatementUpload.id == UUID(message_key),
                    StatementUpload.status == "awaiting_queue",
                )
                .values(status="queued")
            )
            session.commit()
