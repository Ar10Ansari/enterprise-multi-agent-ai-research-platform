"""Domain repository interfaces — abstract contracts for data access.

These interfaces are defined in the domain layer and depend on nothing
from infrastructure. Infrastructure provides concrete implementations.

Following the Dependency Inversion Principle:
- Domain defines WHAT it needs (the interface)
- Infrastructure decides HOW to fulfil it (the implementation)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from uuid import UUID

    from app.domain.entities import Report, ResearchTask, TaskStatus
    from app.domain.value_objects import ReportId, TaskId

T = TypeVar("T")


# ── Generic repository base ───────────────────────────────────────────────────


class AbstractRepository[T](ABC):
    """Generic async repository contract."""

    @abstractmethod
    async def get_by_id(self, entity_id: UUID) -> T | None:
        """Return entity by primary key, or None if not found."""
        ...

    @abstractmethod
    async def save(self, entity: T) -> None:
        """Insert or update the entity (upsert semantics)."""
        ...

    @abstractmethod
    async def delete(self, entity_id: UUID) -> None:
        """Delete entity by primary key."""
        ...


# ── Task repository ───────────────────────────────────────────────────────────


class AbstractTaskRepository(ABC):
    """Contract for ResearchTask persistence."""

    @abstractmethod
    async def get_by_id(self, task_id: TaskId) -> ResearchTask | None:
        """Return task by ID, or None."""
        ...

    @abstractmethod
    async def save(self, task: ResearchTask) -> None:
        """Persist task (insert or update)."""
        ...

    @abstractmethod
    async def list_by_status(
        self,
        status: TaskStatus,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ResearchTask]:
        """Return paginated tasks filtered by status."""
        ...

    @abstractmethod
    async def list_recent(
        self,
        limit: int = 20,
        offset: int = 0,
    ) -> list[ResearchTask]:
        """Return most recent tasks, newest first."""
        ...

    @abstractmethod
    async def count_by_status(self, status: TaskStatus) -> int:
        """Return count of tasks in a given status."""
        ...


# ── Report repository ─────────────────────────────────────────────────────────


class AbstractReportRepository(ABC):
    """Contract for Report persistence."""

    @abstractmethod
    async def get_by_id(self, report_id: ReportId) -> Report | None:
        """Return report by ID, or None."""
        ...

    @abstractmethod
    async def get_by_task_id(self, task_id: TaskId) -> Report | None:
        """Return the report associated with a task, or None."""
        ...

    @abstractmethod
    async def save(self, report: Report) -> None:
        """Persist report (insert only — reports are immutable once created)."""
        ...

    @abstractmethod
    async def delete_by_task_id(self, task_id: TaskId) -> None:
        """Delete report associated with a task (e.g., on task deletion)."""
        ...
