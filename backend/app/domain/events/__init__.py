"""Domain events — immutable facts signalling meaningful state transitions.

Domain events:
- Are named in past tense (something that HAS happened)
- Are immutable dataclasses
- Carry the minimal data needed by consumers
- Are emitted by aggregate roots
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

# ── Base event ────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class DomainEvent:
    """Base class for all domain events."""

    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(tz=UTC))

    @property
    def event_type(self) -> str:
        return self.__class__.__name__

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": str(self.event_id),
            "event_type": self.event_type,
            "occurred_at": self.occurred_at.isoformat(),
        }


# ── Task events ───────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class TaskCreated(DomainEvent):
    """Emitted when a new ResearchTask is successfully persisted."""

    task_id: str = ""
    query_preview: str = ""  # First 100 chars of query (no PII risk)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "task_id": self.task_id,
            "query_preview": self.query_preview,
        }


@dataclass(frozen=True)
class TaskStarted(DomainEvent):
    """Emitted when the LangGraph execution begins for a task."""

    task_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "task_id": self.task_id}


@dataclass(frozen=True)
class TaskCompleted(DomainEvent):
    """Emitted when a task finishes successfully and a report is ready."""

    task_id: str = ""
    report_id: str = ""
    total_steps: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "task_id": self.task_id,
            "report_id": self.report_id,
            "total_steps": self.total_steps,
        }


@dataclass(frozen=True)
class TaskFailed(DomainEvent):
    """Emitted when a task fails (error, step limit, or agent failure)."""

    task_id: str = ""
    reason: str = ""
    step_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "task_id": self.task_id,
            "reason": self.reason,
            "step_count": self.step_count,
        }


# ── Agent events ──────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class AgentCompleted(DomainEvent):
    """Emitted when an individual agent node completes its work."""

    task_id: str = ""
    agent_name: str = ""
    duration_ms: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "task_id": self.task_id,
            "agent_name": self.agent_name,
            "duration_ms": self.duration_ms,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
        }


@dataclass(frozen=True)
class AgentFailed(DomainEvent):
    """Emitted when an agent node encounters a recoverable or fatal error."""

    task_id: str = ""
    agent_name: str = ""
    error_message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "task_id": self.task_id,
            "agent_name": self.agent_name,
            "error_message": self.error_message,
        }


# ── Report events ─────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class ReportGenerated(DomainEvent):
    """Emitted when the final report is assembled by the Citation Agent."""

    task_id: str = ""
    report_id: str = ""
    quality_score: float = 0.0
    citation_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "task_id": self.task_id,
            "report_id": self.report_id,
            "quality_score": self.quality_score,
            "citation_count": self.citation_count,
        }
