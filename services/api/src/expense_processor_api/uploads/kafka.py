from __future__ import annotations

import json
import logging
from concurrent.futures import Future
from datetime import UTC, datetime
from time import monotonic
from uuid import UUID

from confluent_kafka import KafkaError, Message, Producer
from expense_processor_db.models import OutboxEvent, StatementUpload
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..config import settings

logger = logging.getLogger(__name__)
producer = Producer({"bootstrap.servers": settings.kafka_bootstrap_servers})


def publish_outbox_event(event_id: UUID) -> None:
    with Session(settings.engine) as session, session.begin():
        event = session.scalar(
            select(OutboxEvent).where(OutboxEvent.id == event_id).with_for_update()
        )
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


def publish_pending_outbox_events(batch_size: int = 100) -> None:
    with Session(settings.engine) as session:
        event_ids = session.scalars(
            select(OutboxEvent.id)
            .where(OutboxEvent.status == "pending")
            .order_by(OutboxEvent.created_at, OutboxEvent.id)
            .limit(batch_size)
        ).all()
    for event_id in event_ids:
        try:
            publish_outbox_event(event_id)
        except Exception:
            logger.exception("Could not publish outbox event %s", event_id)
