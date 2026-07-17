"""Domain package root."""

from app.domain.entities import (
    AgentRun,
    AgentRunStatus,
    AggregateRoot,
    Report,
    ResearchTask,
    TaskStatus,
)
from app.domain.events import (
    AgentCompleted,
    AgentFailed,
    DomainEvent,
    ReportGenerated,
    TaskCompleted,
    TaskCreated,
    TaskFailed,
    TaskStarted,
)
from app.domain.repositories import (
    AbstractReportRepository,
    AbstractTaskRepository,
)
from app.domain.value_objects import (
    AgentRunId,
    Citation,
    ReportId,
    ResearchQuery,
    TaskId,
    TokenUsage,
)

__all__ = [
    # Repositories
    "AbstractReportRepository",
    "AbstractTaskRepository",
    # Events
    "AgentCompleted",
    "AgentFailed",
    # Entities
    "AgentRun",
    # Value Objects
    "AgentRunId",
    "AgentRunStatus",
    "AggregateRoot",
    "Citation",
    "DomainEvent",
    "Report",
    "ReportGenerated",
    "ReportId",
    "ResearchQuery",
    "ResearchTask",
    "TaskCompleted",
    "TaskCreated",
    "TaskFailed",
    "TaskId",
    "TaskStarted",
    "TaskStatus",
    "TokenUsage",
]
