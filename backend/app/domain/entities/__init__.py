"""Domain entities — behavior-rich objects enforcing business invariants.

Entities are identified by their ID, not by attribute equality.
All business rules and state transitions live here, NOT in services.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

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
from app.domain.value_objects import (
    AgentRunId,
    Citation,
    ReportId,
    ResearchQuery,
    TaskId,
    TokenUsage,
)

# ── Status enumerations ───────────────────────────────────────────────────────


class TaskStatus(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

    @property
    def is_terminal(self) -> bool:
        return self in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED)


class AgentRunStatus(StrEnum):
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


# ── Mixin for domain event collection ────────────────────────────────────────


class AggregateRoot:
    """Mixin that gives aggregates a domain event queue."""

    def __init__(self) -> None:
        self._events: list[DomainEvent] = []

    def collect_events(self) -> list[DomainEvent]:
        """Return and clear the pending domain events."""
        events = list(self._events)
        self._events.clear()
        return events

    def _add_event(self, event: DomainEvent) -> None:
        self._events.append(event)


# ── AgentRun entity (child of ResearchTask aggregate) ────────────────────────


@dataclass
class AgentRun:
    """Records the execution of one agent node within a research task.

    Invariants:
    - duration_ms must be positive when status is COMPLETED
    - error must be set when status is FAILED
    """

    id: AgentRunId
    task_id: TaskId
    agent_name: str
    status: AgentRunStatus = AgentRunStatus.RUNNING
    input_snapshot: dict[str, Any] = field(default_factory=dict)
    output_snapshot: dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0
    token_usage: TokenUsage = field(default_factory=TokenUsage.zero)
    error: str | None = None
    started_at: datetime = field(default_factory=lambda: datetime.now(tz=UTC))
    completed_at: datetime | None = None

    @classmethod
    def create(cls, task_id: TaskId, agent_name: str) -> AgentRun:
        return cls(
            id=AgentRunId.generate(),
            task_id=task_id,
            agent_name=agent_name,
        )

    def complete(
        self,
        output_snapshot: dict[str, Any],
        duration_ms: int,
        token_usage: TokenUsage | None = None,
    ) -> None:
        if self.status != AgentRunStatus.RUNNING:
            raise ValueError(f"Cannot complete AgentRun in status {self.status}")
        self.status = AgentRunStatus.COMPLETED
        self.output_snapshot = output_snapshot
        self.duration_ms = duration_ms
        self.token_usage = token_usage or TokenUsage.zero()
        self.completed_at = datetime.now(tz=UTC)

    def fail(self, error: str) -> None:
        if self.status != AgentRunStatus.RUNNING:
            raise ValueError(f"Cannot fail AgentRun in status {self.status}")
        self.status = AgentRunStatus.FAILED
        self.error = error
        self.completed_at = datetime.now(tz=UTC)


# ── ResearchTask aggregate root ───────────────────────────────────────────────


@dataclass
class ResearchTask(AggregateRoot):
    """Aggregate root for a research task.

    Enforces the task lifecycle state machine:
        PENDING → RUNNING → COMPLETED | FAILED | CANCELLED

    All state transitions emit domain events.
    """

    id: TaskId
    query: ResearchQuery
    status: TaskStatus = TaskStatus.PENDING
    task_graph: list[dict[str, Any]] = field(default_factory=list)
    agent_runs: list[AgentRun] = field(default_factory=list)
    step_count: int = 0
    error_message: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=UTC))
    started_at: datetime | None = None
    completed_at: datetime | None = None

    def __post_init__(self) -> None:
        # AggregateRoot.__init__ must be called when using dataclass inheritance
        super().__init__()

    # ── Factory ───────────────────────────────────────────────────────────────

    @classmethod
    def create(cls, query: ResearchQuery) -> ResearchTask:
        """Create a new ResearchTask in PENDING state."""
        task = cls(id=TaskId.generate(), query=query)
        task._add_event(
            TaskCreated(
                task_id=str(task.id),
                query_preview=str(query)[:100],
            )
        )
        return task

    # ── State machine transitions ─────────────────────────────────────────────

    def start(self) -> None:
        """Transition PENDING → RUNNING."""
        if self.status != TaskStatus.PENDING:
            raise ValueError(f"Cannot start task in status {self.status!r}. Must be PENDING.")
        self.status = TaskStatus.RUNNING
        self.started_at = datetime.now(tz=UTC)
        self._add_event(TaskStarted(task_id=str(self.id)))

    def complete(self, report_id: ReportId) -> None:
        """Transition RUNNING → COMPLETED."""
        if self.status != TaskStatus.RUNNING:
            raise ValueError(f"Cannot complete task in status {self.status!r}. Must be RUNNING.")
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.now(tz=UTC)
        self._add_event(
            TaskCompleted(
                task_id=str(self.id),
                report_id=str(report_id),
                total_steps=self.step_count,
            )
        )

    def fail(self, reason: str) -> None:
        """Transition RUNNING|PENDING → FAILED."""
        if self.status.is_terminal:
            raise ValueError(f"Cannot fail task already in terminal status {self.status!r}")
        self.status = TaskStatus.FAILED
        self.error_message = reason
        self.completed_at = datetime.now(tz=UTC)
        self._add_event(
            TaskFailed(
                task_id=str(self.id),
                reason=reason,
                step_count=self.step_count,
            )
        )

    def cancel(self) -> None:
        """Transition non-terminal → CANCELLED."""
        if self.status.is_terminal:
            raise ValueError(f"Cannot cancel task already in terminal status {self.status!r}")
        self.status = TaskStatus.CANCELLED
        self.completed_at = datetime.now(tz=UTC)

    # ── Agent run management ──────────────────────────────────────────────────

    def record_agent_run(self, agent_run: AgentRun) -> None:
        """Append a completed/failed AgentRun to the task history."""
        self.agent_runs.append(agent_run)
        self.step_count += 1

        if agent_run.status == AgentRunStatus.COMPLETED:
            self._add_event(
                AgentCompleted(
                    task_id=str(self.id),
                    agent_name=agent_run.agent_name,
                    duration_ms=agent_run.duration_ms,
                    prompt_tokens=agent_run.token_usage.prompt_tokens,
                    completion_tokens=agent_run.token_usage.completion_tokens,
                )
            )
        elif agent_run.status == AgentRunStatus.FAILED:
            self._add_event(
                AgentFailed(
                    task_id=str(self.id),
                    agent_name=agent_run.agent_name,
                    error_message=agent_run.error or "",
                )
            )

    def set_task_graph(self, subtasks: list[dict[str, Any]]) -> None:
        """Store the Planner Agent's task decomposition."""
        if self.status != TaskStatus.RUNNING:
            raise ValueError("Can only set task graph on RUNNING tasks")
        self.task_graph = subtasks

    def is_step_limit_reached(self, limit: int = 25) -> bool:
        return self.step_count >= limit


# ── Report aggregate root ─────────────────────────────────────────────────────


@dataclass
class Report(AggregateRoot):
    """Aggregate root for the final research report.

    Invariants:
    - Must have at least one section
    - quality_score must be between 0 and 1
    - citations list may be empty but must be a list
    """

    id: ReportId
    task_id: TaskId
    content: dict[str, Any]  # Structured: {summary, sections, metadata}
    citations: list[Citation]
    quality_score: float
    generated_at: datetime = field(default_factory=lambda: datetime.now(tz=UTC))

    def __post_init__(self) -> None:
        super().__init__()
        self._validate()

    def _validate(self) -> None:
        if not (0.0 <= self.quality_score <= 1.0):
            raise ValueError(f"quality_score must be between 0.0 and 1.0, got {self.quality_score}")
        if "summary" not in self.content:
            raise ValueError("Report content must contain a 'summary' key")
        if "sections" not in self.content:
            raise ValueError("Report content must contain a 'sections' key")

    @classmethod
    def create(
        cls,
        task_id: TaskId,
        content: dict[str, Any],
        citations: list[Citation],
        quality_score: float,
    ) -> Report:
        """Create and validate a new Report, emitting a ReportGenerated event."""
        report = cls(
            id=ReportId.generate(),
            task_id=task_id,
            content=content,
            citations=citations,
            quality_score=quality_score,
        )
        report._add_event(
            ReportGenerated(
                task_id=str(task_id),
                report_id=str(report.id),
                quality_score=quality_score,
                citation_count=len(citations),
            )
        )
        return report
