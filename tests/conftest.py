"""Shared pytest fixtures.

Uses an in-memory SQLite database (via aiosqlite) for fast, isolated tests
instead of requiring a real Postgres instance. All external HTTP calls
(Notion/Asana/Jira/Slack/Anthropic/OpenAI) are mocked with respx/pytest-mock
so tests never touch the network.
"""
import os

os.environ.setdefault("API_KEY", "test-api-key")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("LLM_PROVIDER", "anthropic")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-anthropic-key")
os.environ.setdefault("TASK_PROVIDER", "asana")
os.environ.setdefault("ASANA_ACCESS_TOKEN", "test-asana-token")
os.environ.setdefault("ASANA_PROJECT_ID", "test-project-id")
os.environ.setdefault("SLACK_BOT_TOKEN", "test-slack-token")
os.environ.setdefault("SLACK_SIGNING_SECRET", "test-signing-secret")
os.environ.setdefault("NOTION_API_KEY", "test-notion-key")
os.environ.setdefault("NOTION_DATABASE_ID", "test-database-id")

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.db.models import Base
from src.db.session import get_db


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False, class_=AsyncSession)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session):
    from src.main import app

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def api_headers():
    return {"X-API-Key": "test-api-key"}
