"""Execution timeline — ordered log of graph node executions.

Provides a structured audit trail and progress-tracking view that can be
serialized for the UI, stored in the DB, or used by tests to assert execution
order and timing.
"""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class TimelineEventType(StrEnum):
    NODE_STARTED = "node_started"
    NODE_COMPLETED = "node_completed"
    NODE_FAILED = "node_failed"
    NODE_SKIPPED = "node_skipped"
    NODE_RETRYING = "node_retrying"
    ROUTING = "routing"
    FANOUT = "fanout"
    FANIN = "fanin"
    CHECKPOINT = "checkpoint"
    HUMAN_APPROVAL = "human_approval"
    QUALITY_GATE = "quality_gate"
    WORKFLOW_START = "workflow_start"
    WORKFLOW_END = "workflow_end"


class TimelineEvent(BaseModel):
    """A single timestamped event in the execution timeline."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: TimelineEventType
    node_name: str = Field(default="")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    elapsed_ms: int = Field(default=0)  # ms since timeline start
    duration_ms: int | None = Field(default=None)  # duration of the node/event
    metadata: dict[str, Any] = Field(default_factory=dict)
    success: bool = Field(default=True)
    error: str | None = Field(default=None)


class ExecutionTimeline:
    """Immutable-append execution timeline with progress-tracking helpers.

    Thread-safe for async usage (single-threaded event loop). Each workflow
    execution owns its own timeline instance.
    """

    def __init__(self, workflow_id: str, task_id: str) -> None:
        self.workflow_id = workflow_id
        self.task_id = task_id
        self._events: list[TimelineEvent] = []
        self._start_time: float = time.monotonic()
        self._node_start_times: dict[str, float] = {}

    # ── Recording helpers ─────────────────────────────────────────────────────

    def _elapsed_ms(self) -> int:
        return int((time.monotonic() - self._start_time) * 1000)

    def record_workflow_start(self) -> None:
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.WORKFLOW_START,
                node_name="__workflow__",
                elapsed_ms=0,
                metadata={"workflow_id": self.workflow_id, "task_id": self.task_id},
            )
        )

    def record_workflow_end(self, success: bool, error: str | None = None) -> None:
        elapsed = self._elapsed_ms()
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.WORKFLOW_END,
                node_name="__workflow__",
                elapsed_ms=elapsed,
                duration_ms=elapsed,
                success=success,
                error=error,
                metadata={"workflow_id": self.workflow_id},
            )
        )

    def record_node_start(self, node_name: str, metadata: dict[str, Any] | None = None) -> None:
        self._node_start_times[node_name] = time.monotonic()
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.NODE_STARTED,
                node_name=node_name,
                elapsed_ms=self._elapsed_ms(),
                metadata=metadata or {},
            )
        )

    def record_node_complete(
        self,
        node_name: str,
        metadata: dict[str, Any] | None = None,
    ) -> int:
        """Record completion and return duration_ms."""
        start = self._node_start_times.pop(node_name, self._start_time)
        duration_ms = int((time.monotonic() - start) * 1000)
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.NODE_COMPLETED,
                node_name=node_name,
                elapsed_ms=self._elapsed_ms(),
                duration_ms=duration_ms,
                metadata=metadata or {},
            )
        )
        return duration_ms

    def record_node_failed(
        self,
        node_name: str,
        error: str,
        metadata: dict[str, Any] | None = None,
    ) -> int:
        start = self._node_start_times.pop(node_name, self._start_time)
        duration_ms = int((time.monotonic() - start) * 1000)
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.NODE_FAILED,
                node_name=node_name,
                elapsed_ms=self._elapsed_ms(),
                duration_ms=duration_ms,
                success=False,
                error=error,
                metadata=metadata or {},
            )
        )
        return duration_ms

    def record_node_retry(self, node_name: str, attempt: int, error: str) -> None:
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.NODE_RETRYING,
                node_name=node_name,
                elapsed_ms=self._elapsed_ms(),
                metadata={"attempt": attempt, "error": error},
            )
        )

    def record_routing(
        self,
        source: str,
        target: str,
        reason: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.ROUTING,
                node_name=source,
                elapsed_ms=self._elapsed_ms(),
                metadata={"target": target, "reason": reason, **(metadata or {})},
            )
        )

    def record_fanout(self, nodes: list[str]) -> None:
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.FANOUT,
                node_name="__fanout__",
                elapsed_ms=self._elapsed_ms(),
                metadata={"nodes": nodes},
            )
        )

    def record_fanin(self, nodes: list[str]) -> None:
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.FANIN,
                node_name="__fanin__",
                elapsed_ms=self._elapsed_ms(),
                metadata={"nodes": nodes},
            )
        )

    def record_quality_gate(
        self,
        gate_name: str,
        score: float,
        threshold: float,
        passed: bool,
    ) -> None:
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.QUALITY_GATE,
                node_name=gate_name,
                elapsed_ms=self._elapsed_ms(),
                success=passed,
                metadata={"score": score, "threshold": threshold, "passed": passed},
            )
        )

    def record_checkpoint(self, checkpoint_id: str) -> None:
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.CHECKPOINT,
                node_name="__checkpoint__",
                elapsed_ms=self._elapsed_ms(),
                metadata={"checkpoint_id": checkpoint_id},
            )
        )

    def record_human_approval(self, node_name: str, approved: bool) -> None:
        self._events.append(
            TimelineEvent(
                event_type=TimelineEventType.HUMAN_APPROVAL,
                node_name=node_name,
                elapsed_ms=self._elapsed_ms(),
                metadata={"approved": approved},
            )
        )

    # ── Queries ───────────────────────────────────────────────────────────────

    @property
    def events(self) -> list[TimelineEvent]:
        return list(self._events)

    def completed_nodes(self) -> list[str]:
        return [
            e.node_name for e in self._events if e.event_type == TimelineEventType.NODE_COMPLETED
        ]

    def failed_nodes(self) -> list[str]:
        return [e.node_name for e in self._events if e.event_type == TimelineEventType.NODE_FAILED]

    def node_duration_ms(self, node_name: str) -> int | None:
        for e in reversed(self._events):
            if e.node_name == node_name and e.duration_ms is not None:
                return e.duration_ms
        return None

    def total_elapsed_ms(self) -> int:
        return self._elapsed_ms()

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "task_id": self.task_id,
            "total_elapsed_ms": self.total_elapsed_ms(),
            "events": [e.model_dump(mode="json") for e in self._events],
        }
