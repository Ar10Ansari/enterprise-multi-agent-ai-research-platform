"""Foundational interfaces and base classes for the Agent SDK.

Following the Clean Architecture design: agents are application-layer components
that orchestrate tools, render prompts, and interface with LLM providers.
"""

from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.agents.errors import AgentTimeoutError


class AgentMetadata(BaseModel):
    """Metadata describing an agent's identity and provenance."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(min_length=2, max_length=50)
    description: str = Field(min_length=5)
    version: str = Field(default="0.1.0")
    author: str = Field(default="Enterprise AI Platform")


class AgentCapabilities(BaseModel):
    """Capabilities and permission scopes of an agent."""

    model_config = ConfigDict(frozen=True)

    allowed_tools: list[str] = Field(default_factory=list)
    allowed_domains: list[str] = Field(default_factory=list)  # for web search/crawling
    supports_vision: bool = Field(default=False)
    max_context_tokens: int = Field(default=128000, ge=1)


class AgentConfiguration(BaseModel):
    """Configuration settings for agent execution."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    model_name: str = Field(default="gemini/gemini-2.5-flash")
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    max_iterations: int = Field(default=10, ge=1, le=100)
    timeout_seconds: float = Field(default=60.0, ge=1.0)
    retry_policy: Any = Field(default=None)  # Resolved in policies.py
    additional_settings: dict[str, Any] = Field(default_factory=dict)


class AgentState(BaseModel):
    """The runtime state dictionary of a task run."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    data: dict[str, Any] = Field(default_factory=dict)

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def update(self, delta: dict[str, Any]) -> None:
        self.data.update(delta)

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value


class AgentContext(BaseModel):
    """Execution context for a task run."""

    model_config = ConfigDict(frozen=True)

    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    step_count: int = Field(default=0, ge=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AgentResult(BaseModel):
    """Output of an agent invocation."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    status: str = Field(default="SUCCESS")  # SUCCESS, FAILED, CANCELLED
    data: dict[str, Any] = Field(default_factory=dict)
    duration_ms: int = Field(default=0)
    prompt_tokens: int = Field(default=0)
    completion_tokens: int = Field(default=0)
    error: str | None = Field(default=None)


class AgentExecutionContext(BaseModel):
    """Context governing a single agent execution step, managing timeouts and cancellations."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    context: AgentContext
    start_time: float = Field(default_factory=time.time)
    timeout_seconds: float = Field(default=60.0)
    is_cancelled: bool = Field(default=False)

    def check_constraints(self) -> None:
        """Raise appropriate exceptions if timeout or cancellation occurred."""
        if self.is_cancelled:
            from app.agents.errors import AgentCancellationError

            raise AgentCancellationError("Agent execution has been explicitly cancelled.")
        elapsed = time.time() - self.start_time
        if elapsed > self.timeout_seconds:
            raise AgentTimeoutError(
                f"Agent execution timed out after {self.timeout_seconds} "
                f"seconds (elapsed: {elapsed:.2f}s)."
            )


class BaseAgent(ABC):
    """Abstract base class representing an Agent in the system."""

    def __init__(
        self,
        metadata: AgentMetadata,
        capabilities: AgentCapabilities,
        config: AgentConfiguration,
    ) -> None:
        self.metadata = metadata
        self.capabilities = capabilities
        self.config = config

    @abstractmethod
    async def _execute(
        self,
        state: AgentState,
        exec_ctx: AgentExecutionContext,
    ) -> dict[str, Any]:
        """Perform the agent's core work. Overridden by subclasses."""
        pass

    async def run(
        self,
        state: AgentState,
        context: AgentContext,
    ) -> AgentResult:
        """Execute the agent lifecycle with instrumentation, hooks, and validations."""
        from app.agents.policies import apply_retry_policy

        start_time = time.time()
        exec_ctx = AgentExecutionContext(
            context=context,
            timeout_seconds=self.config.timeout_seconds,
        )

        try:
            # Lifecycle hook: before_run
            await self.before_run(state, context)

            # Apply execution retry policy if configured
            if self.config.retry_policy:
                result_data = await apply_retry_policy(
                    self.config.retry_policy,
                    self._execute,
                    state,
                    exec_ctx,
                )
            else:
                result_data = await self._execute(state, exec_ctx)

            # Lifecycle hook: after_run
            duration_ms = int((time.time() - start_time) * 1000)
            is_dict = isinstance(result_data, dict)
            prompt_tokens = result_data.get("prompt_tokens", 0) if is_dict else 0
            completion_tokens = result_data.get("completion_tokens", 0) if is_dict else 0

            result = AgentResult(
                status="SUCCESS",
                data=result_data,
                duration_ms=duration_ms,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )

            # Record execution metrics automatically
            from app.agents.metrics import metrics_collector

            metrics_collector.record_execution(
                agent_name=self.metadata.name,
                duration_ms=duration_ms,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                success=True,
            )

            await self.after_run(state, context, result)
            return result

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            # Lifecycle hook: on_error
            await self.on_error(state, context, e)

            status = "FAILED"
            from app.agents.errors import AgentCancellationError

            if isinstance(e, AgentCancellationError):
                status = "CANCELLED"

            # Record execution metrics automatically
            from app.agents.metrics import metrics_collector

            metrics_collector.record_execution(
                agent_name=self.metadata.name,
                duration_ms=duration_ms,
                prompt_tokens=0,
                completion_tokens=0,
                success=False,
            )

            return AgentResult(
                status=status,
                data={},
                duration_ms=duration_ms,
                error=str(e),
            )

    async def before_run(self, state: AgentState, context: AgentContext) -> None:  # noqa: B027
        """Lifecycle hook executed before the main run logic."""
        pass

    async def after_run(  # noqa: B027
        self,
        state: AgentState,
        context: AgentContext,
        result: AgentResult,
    ) -> None:
        """Lifecycle hook executed after a successful run logic."""
        pass

    async def on_error(  # noqa: B027
        self,
        state: AgentState,
        context: AgentContext,
        error: Exception,
    ) -> None:
        """Lifecycle hook executed when an exception is raised."""
        pass
