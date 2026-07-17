"""Pytest configuration — shared fixtures for all tests.

Test layers:
- Unit tests: no IO, all domain logic, mock repositories
- Integration tests: real DB (SQLite for speed), real Redis mock
"""

from __future__ import annotations

import os

# Set dummy environment variables required by Settings initialization
os.environ.setdefault("SECRET_KEY", "test-secret-key-32-chars-minimum-length")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")


import asyncio
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.domain.entities import ResearchTask
from app.domain.value_objects import ResearchQuery
from app.infrastructure.db.models import Base
from app.infrastructure.db.unit_of_work import UnitOfWork

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

# ── Test database (in-memory SQLite) ─────────────────────────────────────────

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop_policy():
    """Use the default event loop policy."""
    return asyncio.DefaultEventLoopPolicy()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create an in-memory SQLite engine for the test session."""
    engine = create_async_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Yield a test DB session that rolls back after each test."""
    factory = async_sessionmaker(test_engine, expire_on_commit=False)
    async with factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def uow(db_session: AsyncSession) -> UnitOfWork:
    """Unit of Work backed by the test session."""
    return UnitOfWork(db_session)


# ── Domain fixtures ───────────────────────────────────────────────────────────


@pytest.fixture
def valid_query() -> ResearchQuery:
    return ResearchQuery.create("Analyze the competitive landscape of enterprise AI platforms")


@pytest.fixture
def research_task(valid_query: ResearchQuery) -> ResearchTask:
    return ResearchTask.create(query=valid_query)


# ── HTTP client fixtures ──────────────────────────────────────────────────────


@pytest_asyncio.fixture
async def async_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client wired to the test app with overridden DB session."""
    from app.api.dependencies import get_unit_of_work
    from app.infrastructure.db.unit_of_work import UnitOfWork
    from app.main import create_app

    app = create_app()

    # Override DB dependency to use test session
    async def override_uow() -> AsyncGenerator[UnitOfWork, None]:
        yield UnitOfWork(db_session)

    app.dependency_overrides[get_unit_of_work] = override_uow

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client

    app.dependency_overrides.clear()


# ── Mock fixtures ─────────────────────────────────────────────────────────────


@pytest.fixture
def mock_task_repository() -> AsyncMock:
    """In-memory mock of AbstractTaskRepository."""
    mock = AsyncMock()
    mock.get_by_id.return_value = None
    mock.save.return_value = None
    mock.list_recent.return_value = []
    mock.list_by_status.return_value = []
    mock.count_by_status.return_value = 0
    return mock


@pytest.fixture
def mock_report_repository() -> AsyncMock:
    """In-memory mock of AbstractReportRepository."""
    mock = AsyncMock()
    mock.get_by_id.return_value = None
    mock.get_by_task_id.return_value = None
    mock.save.return_value = None
    return mock


@pytest.fixture
def mock_uow(mock_task_repository: AsyncMock, mock_report_repository: AsyncMock) -> AsyncMock:
    """Unit of Work with mocked repositories."""
    mock = AsyncMock(spec=UnitOfWork)
    mock.tasks = mock_task_repository
    mock.reports = mock_report_repository
    mock.commit = AsyncMock()
    mock.rollback = AsyncMock()
    return mock
