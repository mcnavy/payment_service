import asyncio
import logging
import random
from datetime import datetime, timezone

import httpx
from faststream import FastStream
from faststream.rabbit import RabbitBroker, RabbitExchange, RabbitQueue
from sqlalchemy import update
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings
from src.database import async_session
from src.models import Payment, PaymentStatus
from src.schemas.message import PaymentMessage

logger = logging.getLogger(__name__)

broker = RabbitBroker(settings.rabbitmq_url)
app = FastStream(broker)

dlq_exchange = RabbitExchange(settings.exchange_payments_dlx, type="direct")

main_queue = RabbitQueue(
    settings.queue_payments_new,
    arguments={
        "x-dead-letter-exchange": settings.exchange_payments_dlx,
        "x-dead-letter-routing-key": settings.queue_payments_dlq,
    },
)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=4),
    reraise=True,
)
async def send_webhook(url: str, payload: dict) -> None:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()


async def process_payment(message: PaymentMessage) -> PaymentStatus:
    await asyncio.sleep(random.uniform(2, 5))
    return PaymentStatus.SUCCEEDED if random.random() < 0.9 else PaymentStatus.FAILED


async def update_payment_status(
    payment_id,
    status: PaymentStatus,
    webhook_sent: bool = False,
) -> None:
    async with async_session() as session:
        await session.execute(
            update(Payment)
            .where(Payment.id == payment_id)
            .values(
                status=status,
                processed_at=datetime.now(timezone.utc),
                webhook_sent=webhook_sent,
            )
        )
        await session.commit()


@broker.subscriber(main_queue)
async def handle_payment(data: dict) -> None:
    try:
        message = PaymentMessage(**data)
    except Exception as e:
        logger.error(f"Invalid message format: {e}")
        raise

    status = await process_payment(message)

    webhook_payload = {
        "payment_id": str(message.payment_id),
        "status": status.value,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }

    webhook_sent = False
    try:
        await send_webhook(message.webhook_url, webhook_payload)
        webhook_sent = True
    except Exception as e:
        logger.error(f"Webhook failed for payment {message.payment_id}: {e}")

    await update_payment_status(message.payment_id, status, webhook_sent)

    if not webhook_sent:
        raise Exception(f"Webhook failed for payment {message.payment_id}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(app.run())
