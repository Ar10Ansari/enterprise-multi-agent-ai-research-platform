"""PostgreSQL implementation of AbstractReportRepository."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import select

from app.domain.entities import Report
from app.domain.repositories import AbstractReportRepository
from app.domain.value_objects import Citation, ReportId, TaskId
from app.infrastructure.db.models import ReportModel

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class PgReportRepository(AbstractReportRepository):
    """Concrete PostgreSQL implementation of report persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, report_id: ReportId) -> Report | None:
        stmt = select(ReportModel).where(ReportModel.id == uuid.UUID(str(report_id)))
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return None
        return self._to_entity(model)

    async def get_by_task_id(self, task_id: TaskId) -> Report | None:
        stmt = select(ReportModel).where(ReportModel.task_id == task_id.as_uuid())
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return None
        return self._to_entity(model)

    async def save(self, report: Report) -> None:
        model = ReportModel(
            id=uuid.UUID(str(report.id)),
            task_id=report.task_id.as_uuid(),
            content=report.content,
            citations=[c.to_dict() for c in report.citations],
            quality_score=report.quality_score,
            generated_at=report.generated_at,
        )
        self._session.add(model)
        await self._session.flush()

    async def delete_by_task_id(self, task_id: TaskId) -> None:
        stmt = select(ReportModel).where(ReportModel.task_id == task_id.as_uuid())
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is not None:
            await self._session.delete(model)
            await self._session.flush()

    @staticmethod
    def _to_entity(model: ReportModel) -> Report:
        report = Report.__new__(Report)
        report._events = []
        report.id = ReportId(value=model.id)
        report.task_id = TaskId(value=model.task_id)
        report.content = model.content
        report.quality_score = model.quality_score
        report.generated_at = _ensure_utc(model.generated_at)

        # Reconstruct Citation value objects from JSONB
        report.citations = [
            Citation(
                url=c["url"],
                title=c["title"],
                retrieved_at=datetime.fromisoformat(c["retrieved_at"]),
                snippet=c.get("snippet", ""),
                domain=c.get("domain", ""),
            )
            for c in (model.citations or [])
        ]
        return report


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt
