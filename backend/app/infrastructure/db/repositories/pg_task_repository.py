"""PostgreSQL implementation of AbstractTaskRepository."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import func, select

from app.domain.entities import AgentRun, AgentRunStatus, ResearchTask, TaskStatus
from app.domain.repositories import AbstractTaskRepository
from app.domain.value_objects import (
    AgentRunId,
    ResearchQuery,
    TaskId,
    TokenUsage,
)
from app.infrastructure.db.models import AgentRunModel, ResearchTaskModel

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class PgTaskRepository(AbstractTaskRepository):
    """Concrete PostgreSQL implementation of task persistence.

    Translates between domain entities and SQLAlchemy ORM models.
    Domain entities never import from infrastructure.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ── Public API ────────────────────────────────────────────────────────────

    async def get_by_id(self, task_id: TaskId) -> ResearchTask | None:
        stmt = select(ResearchTaskModel).where(ResearchTaskModel.id == task_id.as_uuid())
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return None
        return self._to_entity(model)

    async def save(self, task: ResearchTask) -> None:
        stmt = select(ResearchTaskModel).where(ResearchTaskModel.id == task.id.as_uuid())
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()

        if model is None:
            model = ResearchTaskModel(id=task.id.as_uuid())
            self._session.add(model)

        self._update_model_from_entity(model, task)

        # Persist new agent runs
        existing_run_ids = {run.id for run in model.agent_runs}
        for agent_run in task.agent_runs:
            run_uuid = uuid.UUID(str(agent_run.id))
            if run_uuid not in existing_run_ids:
                run_model = self._agent_run_to_model(agent_run, task.id.as_uuid())
                model.agent_runs.append(run_model)
                self._session.add(run_model)

        await self._session.flush()

    async def list_by_status(
        self,
        status: TaskStatus,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ResearchTask]:
        stmt = (
            select(ResearchTaskModel)
            .where(ResearchTaskModel.status == status.value)
            .order_by(ResearchTaskModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def list_recent(
        self,
        limit: int = 20,
        offset: int = 0,
    ) -> list[ResearchTask]:
        stmt = (
            select(ResearchTaskModel)
            .order_by(ResearchTaskModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def count_by_status(self, status: TaskStatus) -> int:
        stmt = select(func.count()).where(ResearchTaskModel.status == status.value)
        result = await self._session.execute(stmt)
        return result.scalar_one()

    # ── Private mappers ───────────────────────────────────────────────────────

    @staticmethod
    def _update_model_from_entity(model: ResearchTaskModel, task: ResearchTask) -> None:
        model.query = str(task.query)
        model.status = task.status.value
        model.task_graph = task.task_graph or None
        model.step_count = task.step_count
        model.error_message = task.error_message
        model.started_at = task.started_at
        model.completed_at = task.completed_at

    @staticmethod
    def _to_entity(model: ResearchTaskModel) -> ResearchTask:
        task = ResearchTask.__new__(ResearchTask)
        # Bypass __post_init__ — reconstructing from persistence
        task._events = []
        task.id = TaskId(value=model.id)
        task.query = ResearchQuery(value=model.query)
        task.status = TaskStatus(model.status)
        task.task_graph = model.task_graph if model.task_graph is not None else []
        task.step_count = model.step_count
        task.error_message = model.error_message
        task.created_at = _ensure_utc(model.created_at)
        task.started_at = _ensure_utc(model.started_at) if model.started_at else None
        task.completed_at = _ensure_utc(model.completed_at) if model.completed_at else None
        task.agent_runs = [PgTaskRepository._agent_run_to_entity(run) for run in model.agent_runs]
        return task

    @staticmethod
    def _agent_run_to_entity(model: AgentRunModel) -> AgentRun:
        run = AgentRun.__new__(AgentRun)
        run.id = AgentRunId(value=model.id)
        run.task_id = TaskId(value=model.task_id)
        run.agent_name = model.agent_name
        run.status = AgentRunStatus(model.status)
        run.input_snapshot = model.input_snapshot or {}
        run.output_snapshot = model.output_snapshot or {}
        run.duration_ms = model.duration_ms
        run.token_usage = TokenUsage(
            prompt_tokens=model.prompt_tokens,
            completion_tokens=model.completion_tokens,
            model=model.model_name,
        )
        run.error = model.error
        run.started_at = _ensure_utc(model.started_at)
        run.completed_at = _ensure_utc(model.completed_at) if model.completed_at else None
        return run

    @staticmethod
    def _agent_run_to_model(run: AgentRun, task_uuid: uuid.UUID) -> AgentRunModel:
        return AgentRunModel(
            id=uuid.UUID(str(run.id)),
            task_id=task_uuid,
            agent_name=run.agent_name,
            status=run.status.value,
            input_snapshot=run.input_snapshot,
            output_snapshot=run.output_snapshot,
            duration_ms=run.duration_ms,
            prompt_tokens=run.token_usage.prompt_tokens,
            completion_tokens=run.token_usage.completion_tokens,
            model_name=run.token_usage.model,
            error=run.error,
            started_at=run.started_at,
            completed_at=run.completed_at,
        )


def _ensure_utc(dt: datetime) -> datetime:
    """Ensure datetime is timezone-aware (UTC)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt
