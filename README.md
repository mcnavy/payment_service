# Payment Service

Асинхронный сервис процессинга платежей.

## Конфигурация

Скопируй `.env.example` в `.env` и задай переменные:

```bash
cp .env.example .env
```

**Обязательные переменные:**
- `API_KEY` — ключ для авторизации API запросов

## Запуск

```bash
docker-compose up --build
```

Сервисы:
- API: http://localhost:8000
- RabbitMQ Management: http://localhost:15672 (payments/payments)

## Применение миграций

```bash
docker-compose exec api alembic upgrade head
```

## API

### Создание платежа

```bash
curl -X POST http://localhost:8000/api/v1/payments \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -H "Idempotency-Key: unique-key-123" \
  -d '{
    "amount": "100.50",
    "currency": "USD",
    "description": "Order #123",
    "metadata": {"order_id": "123"},
    "webhook_url": "https://example.com/webhook"
  }'
```

Ответ (202 Accepted):
```json
{
  "payment_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "created_at": "2026-05-12T10:00:00Z"
}
```

### Получение платежа

```bash
curl http://localhost:8000/api/v1/payments/550e8400-e29b-41d4-a716-446655440000 \
  -H "X-API-Key: $API_KEY"
```

Ответ:
```json
{
  "payment_id": "550e8400-e29b-41d4-a716-446655440000",
  "amount": "100.50",
  "currency": "USD",
  "description": "Order #123",
  "metadata": {"order_id": "123"},
  "status": "succeeded",
  "webhook_url": "https://example.com/webhook",
  "created_at": "2026-05-12T10:00:00Z",
  "processed_at": "2026-05-12T10:00:05Z"
}
```

## Тесты

```bash
pip install -r requirements.txt
pytest
```