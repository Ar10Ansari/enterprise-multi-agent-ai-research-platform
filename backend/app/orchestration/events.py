"""Workflow event bus for the orchestration layer.

Publishes typed WorkflowEvents during graph execution so that consumers
(audit trail, timeline, progress tracking, monitoring) can react without
being coupled to the engine internals.

Follows the same pub/sub pattern established in app.agents.events.
"""

from __future__ import annotations

import contextlib
import uuid
from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class WorkflowEventType(StrEnum):
    """Canonical event types emitted during workflow execution."""

    WORKFLOW_STARTED = "workflow.started"
    WORKFLOW_COMPLETED = "workflow.completed"
    WORKFLOW_FAILED = "workflow.failed"
    WORKFLOW_CANCELLED = "workflow.cancelled"
    WORKFLOW_PAUSED = "workflow.paused"  # human approval checkpoint
    WORKFLOW_RESUMED = "workflow.resumed"

    NODE_STARTED = "node.started"
    NODE_COMPLETED = "node.completed"
    NODE_FAILED = "node.failed"
    NODE_SKIPPED = "node.skipped"
    NODE_RETRYING = "node.retrying"

    ROUTING_DECISION = "routing.decision"
    QUALITY_GATE_EVALUATED = "quality_gate.evaluated"
    HUMAN_APPROVAL_REQUESTED = "human_approval.requested"
    HUMAN_APPROVAL_RECEIVED = "human_approval.received"

    CHECKPOINT_SAVED = "checkpoint.saved"
    CHECKPOINT_LOADED = "checkpoint.loaded"

    FANOUT_STARTED = "fanout.started"
    FANIN_COMPLETED = "fanin.completed"

    TOKEN_USAGE_RECORDED = "token_usage.recorded"


class WorkflowEvent(BaseModel):
    """A typed, timestamped event emitted by the workflow engine."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: WorkflowEventType
    workflow_id: str
    task_id: str
    node_name: str = Field(default="")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] = Field(default_factory=dict)


# Subscriber type alias
WorkflowSubscriber = Callable[[WorkflowEvent], Awaitable[None]]


class WorkflowEventBus:
    """Async pub/sub broker for WorkflowEvents.

    Identical architectural pattern to agents.EventBus but typed specifically
    for workflow-level events.
    """

    def __init__(self) -> None:
        self._subscribers: dict[str, list[WorkflowSubscriber]] = defaultdict(list)
        self._global_subscribers: list[WorkflowSubscriber] = []

    def subscribe(self, event_type: WorkflowEventType, callback: WorkflowSubscriber) -> None:
        """Subscribe to a specific event type."""
        if callback not in self._subscribers[event_type]:
            self._subscribers[event_type].append(callback)

    def subscribe_all(self, callback: WorkflowSubscriber) -> None:
        """Subscribe to all event types."""
        if callback not in self._global_subscribers:
            self._global_subscribers.append(callback)

    def unsubscribe(self, event_type: WorkflowEventType, callback: WorkflowSubscriber) -> None:
        if callback in self._subscribers[event_type]:
            self._subscribers[event_type].remove(callback)

    def unsubscribe_all(self, callback: WorkflowSubscriber) -> None:
        if callback in self._global_subscribers:
            self._global_subscribers.remove(callback)

    async def publish(self, event: WorkflowEvent) -> None:
        """Publish an event to all matching subscribers (errors are suppressed)."""
        for sub in self._subscribers.get(event.event_type, []):
            with contextlib.suppress(Exception):
                await sub(event)
        for sub in self._global_subscribers:
            with contextlib.suppress(Exception):
                await sub(event)

    def clear(self) -> None:
        """Remove all subscribers (useful in tests)."""
        self._subscribers.clear()
        self._global_subscribers.clear()


# Module-level singleton — can be replaced in tests or DI containers
workflow_event_bus = WorkflowEventBus()
