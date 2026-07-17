"""Unit tests for WorkflowEventBus."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.orchestration.events import (
    WorkflowEvent,
    WorkflowEventBus,
    WorkflowEventType,
)

pytestmark = pytest.mark.unit


def make_event(event_type: WorkflowEventType = WorkflowEventType.WORKFLOW_STARTED) -> WorkflowEvent:
    return WorkflowEvent(
        event_type=event_type,
        workflow_id="wf-1",
        task_id="task-1",
    )


class TestWorkflowEventBus:
    @pytest.fixture()
    def bus(self) -> WorkflowEventBus:
        return WorkflowEventBus()

    async def test_publish_to_specific_subscriber(self, bus):
        callback = AsyncMock()
        bus.subscribe(WorkflowEventType.WORKFLOW_STARTED, callback)
        event = make_event(WorkflowEventType.WORKFLOW_STARTED)
        await bus.publish(event)
        callback.assert_awaited_once_with(event)

    async def test_specific_subscriber_not_called_for_other_type(self, bus):
        callback = AsyncMock()
        bus.subscribe(WorkflowEventType.WORKFLOW_COMPLETED, callback)
        event = make_event(WorkflowEventType.WORKFLOW_STARTED)
        await bus.publish(event)
        callback.assert_not_awaited()

    async def test_global_subscriber_receives_all(self, bus):
        callback = AsyncMock()
        bus.subscribe_all(callback)
        for et in [WorkflowEventType.WORKFLOW_STARTED, WorkflowEventType.NODE_COMPLETED]:
            await bus.publish(make_event(et))
        assert callback.await_count == 2

    async def test_unsubscribe(self, bus):
        callback = AsyncMock()
        bus.subscribe(WorkflowEventType.WORKFLOW_STARTED, callback)
        bus.unsubscribe(WorkflowEventType.WORKFLOW_STARTED, callback)
        await bus.publish(make_event(WorkflowEventType.WORKFLOW_STARTED))
        callback.assert_not_awaited()

    async def test_unsubscribe_all(self, bus):
        callback = AsyncMock()
        bus.subscribe_all(callback)
        bus.unsubscribe_all(callback)
        await bus.publish(make_event())
        callback.assert_not_awaited()

    async def test_subscriber_error_suppressed(self, bus):
        """Errors in subscribers must not propagate."""

        async def failing_cb(event: WorkflowEvent) -> None:
            raise RuntimeError("subscriber error")

        bus.subscribe_all(failing_cb)
        # Should not raise
        await bus.publish(make_event())

    async def test_no_duplicate_subscription(self, bus):
        callback = AsyncMock()
        bus.subscribe(WorkflowEventType.WORKFLOW_STARTED, callback)
        bus.subscribe(WorkflowEventType.WORKFLOW_STARTED, callback)
        await bus.publish(make_event(WorkflowEventType.WORKFLOW_STARTED))
        callback.assert_awaited_once()

    def test_clear_removes_all_subscribers(self, bus):
        callback = AsyncMock()
        bus.subscribe(WorkflowEventType.WORKFLOW_STARTED, callback)
        bus.subscribe_all(callback)
        bus.clear()
        # No error expected and subscribers gone
        assert not bus._global_subscribers
