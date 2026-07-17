"""Task endpoints — submit and monitor research tasks."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Query, status

from app.api.dependencies import ListTasksDep, SubmitTaskDep, TaskStatusDep
from app.api.exceptions import TaskNotFoundError
from app.application.dtos import SubmitTaskDTO, TaskCreatedDTO, TaskListItemDTO, TaskStatusDTO
from app.application.services import task_orchestrator

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post(
    "",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=TaskCreatedDTO,
    summary="Submit a new research task",
    description=(
        "Accepts a research query and queues it for multi-agent processing. "
        "Returns immediately with a task ID. Poll GET /tasks/{task_id} for status."
    ),
)
async def submit_task(
    payload: SubmitTaskDTO,
    use_case: SubmitTaskDep,
    background_tasks: BackgroundTasks,
) -> TaskCreatedDTO:
    result = await use_case.execute(payload)
    background_tasks.add_task(task_orchestrator.run, str(result.task_id))
    return result


@router.get(
    "",
    response_model=list[TaskListItemDTO],
    summary="List research tasks",
)
async def list_tasks(
    use_case: ListTasksDep,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[TaskListItemDTO]:
    return await use_case.execute(status=status_filter, limit=limit, offset=offset)


@router.get(
    "/{task_id}",
    response_model=TaskStatusDTO,
    summary="Get task status and agent run history",
)
async def get_task(
    task_id: str,
    use_case: TaskStatusDep,
) -> TaskStatusDTO:
    result = await use_case.execute(task_id)
    if result is None:
        raise TaskNotFoundError(task_id)
    return result
