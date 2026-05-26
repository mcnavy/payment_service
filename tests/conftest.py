import os

os.environ.setdefault("API_KEY", "test-api-key")

import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from testcontainers.postgres import PostgresContainer

from src.config import settings
from src.database import get_session
from src.main import app
from src.models import Base

_postgres_container = None
_postgres_url = None


@pytest.fixture(scope="session", autouse=True)
def postgres_container():
    global _postgres_container, _postgres_url
    _postgres_container = PostgresContainer("postgres:16-alpine")
    _postgres_container.start()
    _postgres_url = _postgres_container.get_connection_url().replace(
        "postgresql+psycopg2", "postgresql+asyncpg"
    )
    yield
    _postgres_container.stop()


@pytest_asyncio.fixture
async def client(postgres_container) -> AsyncGenerator[AsyncClient, None]:
    engine = create_async_engine(_postgres_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.fixture
def api_key():
    return settings.api_key
