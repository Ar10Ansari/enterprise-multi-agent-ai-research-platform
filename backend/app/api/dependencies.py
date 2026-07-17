"""FastAPI dependency injection providers.

Central location for all Depends() factories used across route modules.
Following the fastapi-pro skill: use dependency injection for clean architecture.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.use_cases import (
    GetTaskStatusUseCase,
    ListTasksUseCase,
    RetrieveReportUseCase,
    SubmitResearchTaskUseCase,
)
from app.config import Settings, get_settings
from app.infrastructure.db.session import get_db_session
from app.infrastructure.db.unit_of_work import UnitOfWork

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

# ── Settings ──────────────────────────────────────────────────────────────────


def get_app_settings() -> Settings:
    return get_settings()


AppSettings = Annotated[Settings, Depends(get_app_settings)]


# ── Database session ──────────────────────────────────────────────────────────

DBSession = Annotated[AsyncSession, Depends(get_db_session)]


# ── Unit of Work ──────────────────────────────────────────────────────────────


async def get_unit_of_work(
    session: DBSession,
) -> AsyncGenerator[UnitOfWork, None]:
    """Provide a UoW backed by the request-scoped database session."""
    yield UnitOfWork(session)


UoWDep = Annotated[UnitOfWork, Depends(get_unit_of_work)]


# ── Use case factories ────────────────────────────────────────────────────────


def get_submit_task_use_case(uow: UoWDep) -> SubmitResearchTaskUseCase:
    return SubmitResearchTaskUseCase(uow)


def get_task_status_use_case(uow: UoWDep) -> GetTaskStatusUseCase:
    return GetTaskStatusUseCase(uow)


def get_retrieve_report_use_case(uow: UoWDep) -> RetrieveReportUseCase:
    return RetrieveReportUseCase(uow)


def get_list_tasks_use_case(uow: UoWDep) -> ListTasksUseCase:
    return ListTasksUseCase(uow)


SubmitTaskDep = Annotated[SubmitResearchTaskUseCase, Depends(get_submit_task_use_case)]
TaskStatusDep = Annotated[GetTaskStatusUseCase, Depends(get_task_status_use_case)]
ReportDep = Annotated[RetrieveReportUseCase, Depends(get_retrieve_report_use_case)]
ListTasksDep = Annotated[ListTasksUseCase, Depends(get_list_tasks_use_case)]
