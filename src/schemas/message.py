import uuid
from decimal import Decimal

from pydantic import BaseModel

from src.models.payment import Currency


class PaymentMessage(BaseModel):
    payment_id: uuid.UUID
    amount: Decimal
    currency: Currency
    description: str
    metadata: dict
    webhook_url: str
