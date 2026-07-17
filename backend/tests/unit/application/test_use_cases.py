"""Unit tests for application use cases using mocked repositories."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.application.dtos import SubmitTaskDTO
from app.application.use_cases import (
    GetTaskStatusUseCase,
    RetrieveReportUseCase,
    SubmitResearchTaskUseCase,
)
from app.domain.value_objects import TaskId

if TYPE_CHECKING:
    from unittest.mock import AsyncMock

    from app.domain.entities import ResearchTask


class TestSubmitResearchTaskUseCase:
    @pytest.mark.asyncio
    async def test_submit_creates_task(self, mock_uow: AsyncMock):
        use_case = SubmitResearchTaskUseCase(mock_uow)
        dto = SubmitTaskDTO(query="What are the latest developments in multi-agent AI systems?")

        result = await use_case.execute(dto)

        assert result.task_id is not None
        assert result.status == "PENDING"
        assert "/ws/tasks/" in result.stream_url
        mock_uow.tasks.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_submit_returns_202_metadata(self, mock_uow: AsyncMock):
        use_case = SubmitResearchTaskUseCase(mock_uow)
        dto = SubmitTaskDTO(query="Analyze enterprise AI platform competitive dynamics in 2026")

        result = await use_case.execute(dto)

        assert result.estimated_duration_seconds > 0
        assert result.stream_url.startswith("/ws/tasks/")


class TestGetTaskStatusUseCase:
    @pytest.mark.asyncio
    async def test_returns_none_when_not_found(self, mock_uow: AsyncMock):
        mock_uow.tasks.get_by_id.return_value = None
        use_case = GetTaskStatusUseCase(mock_uow)
        result = await use_case.execute(str(TaskId.generate()))
        assert result is None

    @pytest.mark.asyncio
    async def test_returns_dto_when_found(self, mock_uow: AsyncMock, research_task: ResearchTask):
        mock_uow.tasks.get_by_id.return_value = research_task
        use_case = GetTaskStatusUseCase(mock_uow)

        result = await use_case.execute(str(research_task.id))

        assert result is not None
        assert result.task_id == research_task.id.as_uuid()
        assert result.status == "PENDING"

    @pytest.mark.asyncio
    async def test_raises_on_invalid_task_id(self, mock_uow: AsyncMock):
        use_case = GetTaskStatusUseCase(mock_uow)
        with pytest.raises(ValueError, match="Invalid TaskId"):
            await use_case.execute("not-a-uuid")


class TestRetrieveReportUseCase:
    @pytest.mark.asyncio
    async def test_returns_none_when_no_report(self, mock_uow: AsyncMock):
        mock_uow.reports.get_by_task_id.return_value = None
        use_case = RetrieveReportUseCase(mock_uow)
        result = await use_case.execute(str(TaskId.generate()))
        assert result is None
