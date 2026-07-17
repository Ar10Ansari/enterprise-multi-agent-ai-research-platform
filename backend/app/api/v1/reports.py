"""Report endpoints — retrieve final research reports."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.dependencies import ReportDep
from app.api.exceptions import ReportNotFoundError
from app.application.dtos import ReportDTO

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get(
    "/{task_id}",
    response_model=ReportDTO,
    summary="Get the final report for a completed research task",
    description=(
        "Returns the synthesized research report including all sections, "
        "citations, and a quality score assigned by the Critic Agent. "
        "Returns 404 if the task has not yet completed."
    ),
)
async def get_report(task_id: str, use_case: ReportDep) -> ReportDTO:
    result = await use_case.execute(task_id)
    if result is None:
        raise ReportNotFoundError(task_id)
    return result
