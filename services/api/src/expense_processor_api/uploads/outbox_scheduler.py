from __future__ import annotations

import asyncio
import logging

from .kafka import publish_pending_outbox_events

logger = logging.getLogger(__name__)


async def run_outbox_scheduler(interval_seconds: int = 30) -> None:
    while True:
        try:
            await asyncio.to_thread(publish_pending_outbox_events)
        except Exception:
            logger.exception("Outbox publishing cycle failed")
        await asyncio.sleep(interval_seconds)
