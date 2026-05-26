from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://payments:payments@localhost:5432/payments"
    rabbitmq_url: str = "amqp://payments:payments@localhost:5672/"
    api_key: str

    queue_payments_new: str = "payments.new"
    queue_payments_dlq: str = "payments.dlq"
    exchange_payments_dlx: str = "payments.dlx"

    outbox_retention_days: int = 7

    class Config:
        env_file = ".env"


settings = Settings()
