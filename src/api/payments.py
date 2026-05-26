import uuid
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status

from src.api.deps import ApiKeyDep, SessionDep
from src.schemas.payment import PaymentCreate, PaymentDetail, PaymentResponse
from src.services.payment import create_payment, get_payment

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post(
    "",
    response_model=PaymentResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_payment_endpoint(
    data: PaymentCreate,
    idempotency_key: Annotated[str, Header()],
    session: SessionDep,
    _: ApiKeyDep,
):
    payment, _ = await create_payment(session, data, idempotency_key)
    return PaymentResponse(
        payment_id=payment.id,
        status=payment.status,
        created_at=payment.created_at,
    )


@router.get(
    "/{payment_id}",
    response_model=PaymentDetail,
)
async def get_payment_endpoint(
    payment_id: uuid.UUID,
    session: SessionDep,
    _: ApiKeyDep,
):
    payment = await get_payment(session, payment_id)
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )
    return PaymentDetail(
        payment_id=payment.id,
        amount=payment.amount,
        currency=payment.currency,
        description=payment.description,
        metadata=payment.metadata_,
        status=payment.status,
        webhook_url=payment.webhook_url,
        created_at=payment.created_at,
        processed_at=payment.processed_at,
    )
