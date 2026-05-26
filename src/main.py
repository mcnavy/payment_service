from fastapi import FastAPI

from src.api.payments import router as payments_router

app = FastAPI(title="Payment Service")

app.include_router(payments_router, prefix="/api/v1")
