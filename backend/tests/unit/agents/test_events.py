import pytest

from app.agents.events import AgentEvent, EventBus


@pytest.mark.asyncio
async def test_event_bus_pub_sub() -> None:
    bus = EventBus()
    events_received = []

    async def callback(event: AgentEvent) -> None:
        events_received.append(event)

    bus.subscribe("agent_started", callback)

    event = AgentEvent(
        event_type="agent_started",
        agent_name="tester",
        task_id="task-123",
        payload={"msg": "starting"},
    )

    await bus.publish(event)

    assert len(events_received) == 1
    assert events_received[0].event_type == "agent_started"
    assert events_received[0].payload == {"msg": "starting"}


@pytest.mark.asyncio
async def test_event_bus_unsubscribe() -> None:
    bus = EventBus()
    events_received = []

    async def callback(event: AgentEvent) -> None:
        events_received.append(event)

    bus.subscribe("agent_started", callback)
    bus.unsubscribe("agent_started", callback)

    event = AgentEvent(
        event_type="agent_started",
        agent_name="tester",
        task_id="task-123",
    )
    await bus.publish(event)

    assert len(events_received) == 0


@pytest.mark.asyncio
async def test_event_bus_subscribe_all() -> None:
    bus = EventBus()
    events_received = []

    async def callback(event: AgentEvent) -> None:
        events_received.append(event)

    bus.subscribe_all(callback)

    event1 = AgentEvent(event_type="agent_started", agent_name="t", task_id="1")
    event2 = AgentEvent(event_type="tool_started", agent_name="t", task_id="1")

    await bus.publish(event1)
    await bus.publish(event2)

    assert len(events_received) == 2
    assert events_received[0].event_type == "agent_started"
    assert events_received[1].event_type == "tool_started"


@pytest.mark.asyncio
async def test_event_bus_handles_callback_exceptions() -> None:
    bus = EventBus()
    succeeded = False

    async def bad_callback(event: AgentEvent) -> None:
        raise ValueError("Something went wrong!")

    async def good_callback(event: AgentEvent) -> None:
        nonlocal succeeded
        succeeded = True

    bus.subscribe("test_event", bad_callback)
    bus.subscribe("test_event", good_callback)

    event = AgentEvent(event_type="test_event", agent_name="t", task_id="1")

    # Should not raise exception and should still call good_callback
    await bus.publish(event)

    assert succeeded is True
