import uuid

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_create_payment(client: AsyncClient, api_key: str):
    idempotency_key = str(uuid.uuid4())
    response = await client.post(
        "/api/v1/payments",
        json={
            "amount": "100.50",
            "currency": "USD",
            "description": "Test payment",
            "metadata": {"order_id": "123"},
            "webhook_url": "https://example.com/webhook",
        },
        headers={
            "X-API-Key": api_key,
            "Idempotency-Key": idempotency_key,
        },
    )

    assert response.status_code == 202
    data = response.json()
    assert "payment_id" in data
    assert data["status"] == "pending"


async def test_create_payment_idempotency(client: AsyncClient, api_key: str):
    idempotency_key = str(uuid.uuid4())
    headers = {"X-API-Key": api_key, "Idempotency-Key": idempotency_key}
    payload = {
        "amount": "50.00",
        "currency": "EUR",
        "description": "Idempotent payment",
        "metadata": {},
        "webhook_url": "https://example.com/webhook",
    }

    response1 = await client.post("/api/v1/payments", json=payload, headers=headers)
    response2 = await client.post("/api/v1/payments", json=payload, headers=headers)

    assert response1.status_code == 202
    assert response2.status_code == 202
    assert response1.json()["payment_id"] == response2.json()["payment_id"]


async def test_get_payment(client: AsyncClient, api_key: str):
    idempotency_key = str(uuid.uuid4())
    create_response = await client.post(
        "/api/v1/payments",
        json={
            "amount": "200.00",
            "currency": "RUB",
            "description": "Get test",
            "metadata": {},
            "webhook_url": "https://example.com/webhook",
        },
        headers={
            "X-API-Key": api_key,
            "Idempotency-Key": idempotency_key,
        },
    )
    payment_id = create_response.json()["payment_id"]

    response = await client.get(
        f"/api/v1/payments/{payment_id}",
        headers={"X-API-Key": api_key},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["payment_id"] == payment_id
    assert data["amount"] == "200.00"
    assert data["currency"] == "RUB"
    assert data["description"] == "Get test"


async def test_get_payment_not_found(client: AsyncClient, api_key: str):
    random_id = uuid.uuid4()
    response = await client.get(
        f"/api/v1/payments/{random_id}",
        headers={"X-API-Key": api_key},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Payment not found"


async def test_unauthorized_without_api_key(client: AsyncClient):
    response = await client.post(
        "/api/v1/payments",
        json={
            "amount": "100.00",
            "currency": "USD",
            "description": "Test",
            "metadata": {},
            "webhook_url": "https://example.com/webhook",
        },
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )

    assert response.status_code == 422


async def test_unauthorized_with_invalid_api_key(client: AsyncClient):
    response = await client.post(
        "/api/v1/payments",
        json={
            "amount": "100.00",
            "currency": "USD",
            "description": "Test",
            "metadata": {},
            "webhook_url": "https://example.com/webhook",
        },
        headers={
            "X-API-Key": "wrong-key",
            "Idempotency-Key": str(uuid.uuid4()),
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"


async def test_get_payment_unauthorized(client: AsyncClient, api_key: str):
    idempotency_key = str(uuid.uuid4())
    create_response = await client.post(
        "/api/v1/payments",
        json={
            "amount": "100.00",
            "currency": "USD",
            "description": "Auth test",
            "metadata": {},
            "webhook_url": "https://example.com/webhook",
        },
        headers={
            "X-API-Key": api_key,
            "Idempotency-Key": idempotency_key,
        },
    )
    payment_id = create_response.json()["payment_id"]

    response = await client.get(
        f"/api/v1/payments/{payment_id}",
        headers={"X-API-Key": "wrong-key"},
    )

    assert response.status_code == 401
