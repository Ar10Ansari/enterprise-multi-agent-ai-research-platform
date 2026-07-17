"""Unit of Work pattern — groups repository operations into a single transaction.

The UoW ensures that all repository operations within a use case
either commit together or roll back together.

Usage in use case:
    async with unit_of_work() as uow:
        task = await uow.tasks.get_by_id(task_id)
        task.start()
        await uow.tasks.save(task)
        # Commit happens automatically on context manager exit
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from app.infrastructure.db.repositories.pg_report_repository import PgReportRepository
from app.infrastructure.db.repositories.pg_task_repository import PgTaskRepository
from app.infrastructure.db.session import _get_session_factory

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from sqlalchemy.ext.asyncio import AsyncSession


class UnitOfWork:
    """Holds a single database session shared across all repositories.

    All repository instances within one UoW share the same session,
    guaranteeing transactional consistency.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.tasks: PgTaskRepository = PgTaskRepository(session)
        self.reports: PgReportRepository = PgReportRepository(session)

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    async def flush(self) -> None:
        """Flush pending changes without committing."""
        await self._session.flush()


@asynccontextmanager
async def unit_of_work() -> AsyncGenerator[UnitOfWork, None]:
    """Async context manager that provides a UoW with automatic commit/rollback."""
    factory = _get_session_factory()
    async with factory() as session:
        uow = UnitOfWork(session)
        try:
            yield uow
            await uow.commit()
        except Exception:
            await uow.rollback()
            raise
