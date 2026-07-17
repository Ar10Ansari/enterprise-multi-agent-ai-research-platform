"""Use cases for the research platform.

Each use case is a single-purpose class with one public method.
Use cases:
- Orchestrate domain logic
- Do NOT contain business rules (those live in domain entities)
- Do NOT know about HTTP or FastAPI
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from app.application.dtos import (
    AgentRunDTO,
    CitationDTO,
    ReportDTO,
    SubmitTaskDTO,
    TaskCreatedDTO,
    TaskListItemDTO,
    TaskStatusDTO,
)
from app.config import get_logger
from app.domain.entities import ResearchTask, TaskStatus
from app.domain.value_objects import ResearchQuery, TaskId
from app.infrastructure.events.event_bus import event_bus

if TYPE_CHECKING:
    from app.infrastructure.db.unit_of_work import UnitOfWork

log = get_logger(__name__)


# ── SubmitResearchTask ────────────────────────────────────────────────────────


class SubmitResearchTaskUseCase:
    """Validate and persist a new research task.

    Does NOT start the graph execution — that is done by the
    background task orchestrator after this use case completes.
    """

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, dto: SubmitTaskDTO) -> TaskCreatedDTO:
        query = ResearchQuery.create(dto.query)
        task = ResearchTask.create(query=query)

        await self._uow.tasks.save(task)

        # Publish domain events
        events = task.collect_events()
        await event_bus.publish_all(events)

        log.info(
            "use_case.submit_task.completed",
            task_id=str(task.id),
            query_len=len(query),
        )

        return TaskCreatedDTO(
            task_id=task.id.as_uuid(),
            status=task.status.value,
            estimated_duration_seconds=90,
            stream_url=f"/ws/tasks/{task.id}/stream",
        )


# ── GetTaskStatus ─────────────────────────────────────────────────────────────


class GetTaskStatusUseCase:
    """Retrieve the current status of a research task."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, task_id_str: str) -> TaskStatusDTO | None:
        task_id = TaskId.from_string(task_id_str)
        task = await self._uow.tasks.get_by_id(task_id)
        if task is None:
            return None

        return TaskStatusDTO(
            task_id=task.id.as_uuid(),
            status=task.status.value,
            step_count=task.step_count,
            query_preview=str(task.query)[:100],
            error_message=task.error_message,
            created_at=task.created_at,
            started_at=task.started_at,
            completed_at=task.completed_at,
            agent_runs=[
                AgentRunDTO(
                    id=uuid.UUID(str(run.id)),
                    agent_name=run.agent_name,
                    status=run.status.value,
                    duration_ms=run.duration_ms,
                    prompt_tokens=run.token_usage.prompt_tokens,
                    completion_tokens=run.token_usage.completion_tokens,
                    error=run.error,
                    started_at=run.started_at,
                    completed_at=run.completed_at,
                )
                for run in task.agent_runs
            ],
        )


# ── RetrieveReport ────────────────────────────────────────────────────────────


class RetrieveReportUseCase:
    """Retrieve the final report for a completed research task."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, task_id_str: str) -> ReportDTO | None:
        task_id = TaskId.from_string(task_id_str)
        report = await self._uow.reports.get_by_task_id(task_id)
        if report is None:
            return None

        return ReportDTO(
            report_id=uuid.UUID(str(report.id)),
            task_id=report.task_id.as_uuid(),
            content=report.content,
            citations=[
                CitationDTO(
                    url=c.url,
                    title=c.title,
                    retrieved_at=c.retrieved_at,
                    snippet=c.snippet,
                    domain=c.domain,
                )
                for c in report.citations
            ],
            quality_score=report.quality_score,
            generated_at=report.generated_at,
        )


# ── ListTasks ─────────────────────────────────────────────────────────────────


class ListTasksUseCase:
    """Return a paginated list of recent tasks."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[TaskListItemDTO]:
        if status is not None:
            tasks = await self._uow.tasks.list_by_status(
                TaskStatus(status), limit=limit, offset=offset
            )
        else:
            tasks = await self._uow.tasks.list_recent(limit=limit, offset=offset)

        return [
            TaskListItemDTO(
                task_id=task.id.as_uuid(),
                status=task.status.value,
                query_preview=str(task.query)[:100],
                step_count=task.step_count,
                created_at=task.created_at,
                completed_at=task.completed_at,
            )
            for task in tasks
        ]
