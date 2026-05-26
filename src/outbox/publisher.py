import asyncio
import logging
import signal
from datetime import datetime, timedelta, timezone

from faststream.rabbit import RabbitBroker
from sqlalchemy import delete, select, update

from src.config import settings
from src.database import async_session
from src.models import Outbox

logger = logging.getLogger(__name__)

POLL_INTERVAL = 1.0
BATCH_SIZE = 100
CLEANUP_INTERVAL = 3600

_shutdown = False


def handle_shutdown(signum, frame):
    global _shutdown
    logger.info("Shutdown signal received")
    _shutdown = True


async def publish_outbox_events(broker: RabbitBroker) -> int:
    async with async_session() as session:
        result = await session.execute(
            select(Outbox)
            .where(Outbox.processed_at.is_(None))
            .order_by(Outbox.created_at)
            .limit(BATCH_SIZE)
            .with_for_update(skip_locked=True)
        )
        events = result.scalars().all()

        if not events:
            return 0

        published = 0
        for event in events:
            try:
                await broker.publish(
                    event.payload,
                    queue=settings.queue_payments_new,
                )
                await session.execute(
                    update(Outbox)
                    .where(Outbox.id == event.id)
                    .values(processed_at=datetime.now(timezone.utc))
                )
                published += 1
            except Exception as e:
                logger.error(f"Failed to publish outbox event {event.id}: {e}")
                continue

        await session.commit()
        return published


async def cleanup_old_events() -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=settings.outbox_retention_days)
    async with async_session() as session:
        result = await session.execute(
            delete(Outbox)
            .where(Outbox.processed_at.isnot(None))
            .where(Outbox.processed_at < cutoff)
        )
        await session.commit()
        return result.rowcount


async def run_publisher():
    global _shutdown

    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    broker = RabbitBroker(settings.rabbitmq_url)
    await broker.start()

    last_cleanup = 0

    try:
        while not _shutdown:
            count = await publish_outbox_events(broker)
            if count > 0:
                logger.info(f"Published {count} events")

            now = asyncio.get_event_loop().time()
            if now - last_cleanup > CLEANUP_INTERVAL:
                deleted = await cleanup_old_events()
                if deleted:
                    logger.info(f"Cleaned up {deleted} old outbox events")
                last_cleanup = now

            await asyncio.sleep(POLL_INTERVAL)
    finally:
        await broker.close()
        logger.info("Publisher stopped")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_publisher())
