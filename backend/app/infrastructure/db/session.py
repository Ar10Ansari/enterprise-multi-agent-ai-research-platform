"""Async SQLAlchemy session factory and engine configuration."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_logger, settings

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

log = get_logger(__name__)

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _get_engine() -> AsyncEngine:
    """Return (or lazily create) the async engine."""
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            settings.database_url_str,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_timeout=settings.db_pool_timeout,
            pool_pre_ping=True,  # Detect stale connections
            echo=settings.db_echo,
        )
        log.info("db.engine.created", pool_size=settings.db_pool_size)
    return _engine


def _get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return (or lazily create) the async session factory."""
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=_get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,  # Avoids lazy-load errors after commit
            autoflush=False,
            autocommit=False,
        )
    return _session_factory


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields a managed AsyncSession.

    Usage in route:
        async def endpoint(session: AsyncSession = Depends(get_db_session)):
            ...

    The session is committed on success and rolled back on exception.
    """
    factory = _get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@asynccontextmanager
async def db_session_context() -> AsyncGenerator[AsyncSession, None]:
    """Context manager for non-DI contexts (use cases, background tasks).

    Usage:
        async with db_session_context() as session:
            repo = PgTaskRepository(session)
            ...
    """
    factory = _get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def close_db() -> None:
    """Dispose the engine and all pooled connections.

    Call during application shutdown (lifespan).
    """
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        log.info("db.engine.disposed")
        _engine = None
        _session_factory = None
