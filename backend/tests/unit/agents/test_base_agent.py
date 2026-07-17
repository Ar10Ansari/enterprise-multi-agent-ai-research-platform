import asyncio
from typing import Any

import pytest

from app.agents.base import (
    AgentCapabilities,
    AgentConfiguration,
    AgentContext,
    AgentExecutionContext,
    AgentMetadata,
    AgentResult,
    AgentState,
    BaseAgent,
)
from app.agents.errors import (
    AgentCancellationError,
    AgentTimeoutError,
)
from app.agents.policies import RetryPolicy


class DummyAgent(BaseAgent):
    """Simple agent implementation for testing lifecycle and policies."""

    def __init__(
        self,
        metadata: AgentMetadata,
        capabilities: AgentCapabilities,
        config: AgentConfiguration,
    ) -> None:
        super().__init__(metadata, capabilities, config)
        self.before_run_called = False
        self.after_run_called = False
        self.on_error_called = False
        self.on_error_exception = None

    async def _execute(
        self,
        state: AgentState,
        exec_ctx: AgentExecutionContext,
    ) -> dict[str, Any]:
        exec_ctx.check_constraints()
        val = state.get("input_key", "default")

        # Simulate delay if requested
        if state.get("delay"):
            await asyncio.sleep(state.get("delay"))
            exec_ctx.check_constraints()

        return {"output_key": f"{val}_processed"}

    async def before_run(self, state: AgentState, context: AgentContext) -> None:
        self.before_run_called = True

    async def after_run(
        self,
        state: AgentState,
        context: AgentContext,
        result: AgentResult,
    ) -> None:
        self.after_run_called = True

    async def on_error(
        self,
        state: AgentState,
        context: AgentContext,
        error: Exception,
    ) -> None:
        self.on_error_called = True
        self.on_error_exception = error


@pytest.fixture
def agent_setup() -> tuple[AgentMetadata, AgentCapabilities, AgentConfiguration]:
    metadata = AgentMetadata(name="dummy", description="A test dummy agent")
    capabilities = AgentCapabilities()
    config = AgentConfiguration(timeout_seconds=2.0)
    return metadata, capabilities, config


@pytest.mark.asyncio
async def test_agent_successful_lifecycle(agent_setup) -> None:
    metadata, capabilities, config = agent_setup
    agent = DummyAgent(metadata, capabilities, config)

    state = AgentState(data={"input_key": "hello"})
    context = AgentContext()

    result = await agent.run(state, context)

    assert result.status == "SUCCESS"
    assert result.data == {"output_key": "hello_processed"}
    assert result.error is None
    assert agent.before_run_called is True
    assert agent.after_run_called is True
    assert agent.on_error_called is False


@pytest.mark.asyncio
async def test_agent_timeout_handling(agent_setup) -> None:
    metadata, capabilities, config = agent_setup
    config.timeout_seconds = 0.05
    agent = DummyAgent(metadata, capabilities, config)

    state = AgentState(data={"delay": 0.1})
    context = AgentContext()

    result = await agent.run(state, context)

    assert result.status == "FAILED"
    assert "timed out" in result.error
    assert agent.before_run_called is True
    assert agent.after_run_called is False
    assert agent.on_error_called is True
    assert isinstance(agent.on_error_exception, AgentTimeoutError)


@pytest.mark.asyncio
async def test_agent_cancellation(agent_setup) -> None:
    metadata, capabilities, config = agent_setup

    # Custom executor that triggers cancellation check
    class CancelledAgent(DummyAgent):
        async def _execute(
            self,
            state: AgentState,
            exec_ctx: AgentExecutionContext,
        ) -> dict[str, Any]:
            exec_ctx.is_cancelled = True
            exec_ctx.check_constraints()
            return {}

    cancelled_agent = CancelledAgent(metadata, capabilities, config)
    state = AgentState()
    context = AgentContext()

    result = await cancelled_agent.run(state, context)

    assert result.status == "CANCELLED"
    assert "cancelled" in result.error.lower()
    assert cancelled_agent.on_error_called is True
    assert isinstance(cancelled_agent.on_error_exception, AgentCancellationError)


@pytest.mark.asyncio
async def test_agent_retry_policy(agent_setup) -> None:
    metadata, capabilities, config = agent_setup
    policy = RetryPolicy(max_retries=2, initial_delay=0.01, backoff_factor=1.5)
    config.retry_policy = policy

    attempts = 0

    class FailingDummyAgent(BaseAgent):
        async def _execute(
            self,
            state: AgentState,
            exec_ctx: AgentExecutionContext,
        ) -> dict[str, Any]:
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise ValueError(f"Failure attempt {attempts}")
            return {"attempt": attempts}

    agent = FailingDummyAgent(metadata, capabilities, config)
    state = AgentState()
    context = AgentContext()

    result = await agent.run(state, context)

    assert result.status == "SUCCESS"
    assert result.data == {"attempt": 3}
    assert attempts == 3
