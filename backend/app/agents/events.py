"""Event definitions and asynchronous publishing/subscription interfaces."""

from __future__ import annotations

import contextlib
import uuid
from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field


class AgentEvent(BaseModel):
    """Event fired during the lifecycle of agent or tool execution."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = Field(min_length=1)  # e.g., "agent_started", "tool_completed"
    agent_name: str = Field(min_length=1)
    task_id: str = Field(min_length=1)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] = Field(default_factory=dict)


# Callback type for event handlers
EventSubscriber = Callable[[AgentEvent], Awaitable[None]]


class EventBus:
    """In-memory pub/sub broker for AgentEvents."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventSubscriber]] = defaultdict(list)
        self._global_subscribers: list[EventSubscriber] = []

    def subscribe(self, event_type: str, callback: EventSubscriber) -> None:
        """Register an async callback for a specific event type."""
        if callback not in self._subscribers[event_type]:
            self._subscribers[event_type].append(callback)

    def subscribe_all(self, callback: EventSubscriber) -> None:
        """Register an async callback for all events."""
        if callback not in self._global_subscribers:
            self._global_subscribers.append(callback)

    def unsubscribe(self, event_type: str, callback: EventSubscriber) -> None:
        """Deregister an async callback for a specific event type."""
        if callback in self._subscribers[event_type]:
            self._subscribers[event_type].remove(callback)

    def unsubscribe_all(self, callback: EventSubscriber) -> None:
        """Deregister an async callback from the global list."""
        if callback in self._global_subscribers:
            self._global_subscribers.remove(callback)

    async def publish(self, event: AgentEvent) -> None:
        """Asynchronously publish an event to all interested subscribers."""
        # Notify specific subscribers
        subscribers = self._subscribers.get(event.event_type, [])
        for sub in subscribers:
            with contextlib.suppress(Exception):
                await sub(event)

        # Notify global subscribers
        for sub in self._global_subscribers:
            with contextlib.suppress(Exception):
                await sub(event)


# Global singleton instance for easy DI and access
event_bus = EventBus()
