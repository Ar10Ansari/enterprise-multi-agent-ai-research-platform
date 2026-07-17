"""In-process event bus — publishes domain events to registered handlers.

This is a lightweight, synchronous-in-process event bus for domain events.
It is NOT a replacement for a message broker (Kafka, RabbitMQ).

Use cases:
- Logging domain events
- Publishing to Redis pub/sub for WebSocket streaming
- Triggering side-effects that don't need external durability

For production cross-service messaging, graduate to Redis Streams or Kafka.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import TypeVar

from app.config import get_logger
from app.domain.events import DomainEvent

log = get_logger(__name__)

# Type alias for async event handlers
EventHandler = Callable[[DomainEvent], Awaitable[None]]

T = TypeVar("T", bound=DomainEvent)


class EventBus:
    """Simple async in-process event bus.

    Handlers registered for a specific event type are called when an event
    of that type (or subtype) is published.

    Thread safety: all operations should occur in the same asyncio event loop.
    """

    def __init__(self) -> None:
        self._handlers: dict[type[DomainEvent], list[EventHandler]] = defaultdict(list)

    def subscribe(
        self,
        event_type: type[T],
        handler: Callable[[T], Awaitable[None]],
    ) -> None:
        """Register an async handler for a domain event type.

        Args:
            event_type: The domain event class to handle.
            handler: Async callable that receives the event.
        """
        self._handlers[event_type].append(handler)  # type: ignore[arg-type]
        log.debug(
            "event_bus.handler_registered",
            event_type=event_type.__name__,
            handler=handler.__qualname__,
        )

    async def publish(self, event: DomainEvent) -> None:
        """Publish an event — calls all registered handlers concurrently.

        Failures in individual handlers are caught and logged; they do NOT
        propagate to prevent one bad handler from failing the whole pipeline.
        """
        handlers = self._handlers.get(type(event), [])
        if not handlers:
            log.debug("event_bus.no_handlers", event_type=event.event_type)
            return

        log.debug(
            "event_bus.publishing",
            event_type=event.event_type,
            event_id=str(event.event_id),
            handler_count=len(handlers),
        )

        results = await asyncio.gather(
            *[handler(event) for handler in handlers],
            return_exceptions=True,
        )

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                log.error(
                    "event_bus.handler_failed",
                    event_type=event.event_type,
                    handler=handlers[i].__qualname__,
                    error=str(result),
                )

    async def publish_all(self, events: list[DomainEvent]) -> None:
        """Publish multiple domain events sequentially."""
        for event in events:
            await self.publish(event)


# Module-level singleton — one bus per process
event_bus = EventBus()
