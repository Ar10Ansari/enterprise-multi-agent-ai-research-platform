import pytest
from pydantic import BaseModel, Field

from app.agents.base import AgentCapabilities, AgentContext, AgentExecutionContext
from app.agents.errors import ToolPermissionError
from app.agents.events import event_bus
from app.agents.tools import BaseTool, ToolExecutor, ToolRegistry


class AddArgsSchema(BaseModel):
    x: int = Field(description="First number")
    y: int = Field(description="Second number")


class AddTool(BaseTool):
    name = "add"
    description = "Add two numbers"
    args_schema = AddArgsSchema

    async def _execute(self, x: int, y: int) -> int:
        return x + y


class SimpleTool(BaseTool):
    name = "simple"
    description = "Returns simple string"

    async def _execute(self) -> str:
        return "simple_result"


def test_tool_registration() -> None:
    registry = ToolRegistry()
    tool = AddTool()
    registry.register(tool)

    assert registry.get("add") == tool
    assert registry.get("nonexistent") is None
    assert tool in registry.list_tools()


@pytest.mark.asyncio
async def test_tool_successful_run() -> None:
    tool = AddTool()
    result = await tool.run(x=5, y=3)

    assert result.status == "success"
    assert result.data == 8
    assert result.retrieved_at is not None


@pytest.mark.asyncio
async def test_tool_validation_error_run() -> None:
    tool = AddTool()
    result = await tool.run(x="not_an_int", y=3)

    assert result.status == "error"
    assert "validation error" in result.data.lower()


@pytest.mark.asyncio
async def test_tool_executor_authorizes_correctly() -> None:
    registry = ToolRegistry()
    tool = SimpleTool()
    registry.register(tool)

    executor = ToolExecutor(registry)

    # Setup allowed agent execution context
    capabilities = AgentCapabilities(allowed_tools=["simple"])
    exec_ctx = AgentExecutionContext(
        context=AgentContext(),
        timeout_seconds=2.0,
    )

    # 1. Allowed tool execution
    result = await executor.execute("simple", {}, capabilities, exec_ctx)
    assert result.status == "success"
    assert result.data == "simple_result"

    # 2. Denied tool execution
    denied_capabilities = AgentCapabilities(allowed_tools=["add"])
    with pytest.raises(ToolPermissionError):
        await executor.execute("simple", {}, denied_capabilities, exec_ctx)


@pytest.mark.asyncio
async def test_tool_executor_publishes_events() -> None:
    registry = ToolRegistry()
    tool = SimpleTool()
    registry.register(tool)

    executor = ToolExecutor(registry)
    capabilities = AgentCapabilities(allowed_tools=["simple"])
    exec_ctx = AgentExecutionContext(
        context=AgentContext(task_id="task-111", session_id="session-222"),
        timeout_seconds=2.0,
    )

    events = []

    async def track_events(event):
        events.append(event)

    event_bus.subscribe_all(track_events)

    await executor.execute("simple", {}, capabilities, exec_ctx)

    event_bus.unsubscribe_all(track_events)

    # Verify tool_started and tool_completed are fired
    started_event = next((e for e in events if e.event_type == "tool_started"), None)
    completed_event = next((e for e in events if e.event_type == "tool_completed"), None)

    assert started_event is not None
    assert started_event.task_id == "task-111"
    assert started_event.payload["tool_name"] == "simple"

    assert completed_event is not None
    assert completed_event.task_id == "task-111"
    assert completed_event.payload["tool_name"] == "simple"
    assert completed_event.payload["status"] == "success"
