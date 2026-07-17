"""Base tool class, registry, and execution abstraction."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from app.agents.errors import ToolExecutionError
from app.agents.permissions import PermissionVerifier

if TYPE_CHECKING:
    from app.agents.base import AgentCapabilities, AgentExecutionContext


class ToolResult(BaseModel):
    """Standardized tool execution output contract."""

    status: str = Field(default="success")  # "success" or "error"
    data: Any = Field(default=None)
    source_url: str | None = Field(default=None)
    retrieved_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class BaseTool(ABC):
    """Abstract base class representing a tool that can be executed by agents."""

    name: str
    description: str
    args_schema: type[BaseModel] | None = None

    @abstractmethod
    async def _execute(self, **kwargs: Any) -> Any:
        """Core execution logic. Overridden by subclasses."""
        pass

    async def run(self, **kwargs: Any) -> ToolResult:
        """Run tool execution, validating arguments if a schema is defined."""
        try:
            # Validate args if schema exists
            if self.args_schema:
                validated = self.args_schema(**kwargs)
                args = validated.model_dump()
            else:
                args = kwargs

            data = await self._execute(**args)

            # If the tool already returned a ToolResult, bypass wrapping
            if isinstance(data, ToolResult):
                return data

            source_url = None
            if isinstance(data, dict):
                source_url = data.get("source_url")

            return ToolResult(
                status="success",
                data=data,
                source_url=source_url,
            )
        except Exception as e:
            return ToolResult(
                status="error",
                data=str(e),
            )


class ToolRegistry:
    """Registry managing available tools in the platform."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """Register a new tool."""
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        """Lookup a tool by name."""
        return self._tools.get(name)

    def list_tools(self) -> list[BaseTool]:
        """List all registered tools."""
        return list(self._tools.values())

    def clear(self) -> None:
        """Clear all registered tools."""
        self._tools.clear()


class ToolExecutor:
    """Abstraction for executing tools securely with permissions and cancellation checks."""

    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    async def execute(
        self,
        tool_name: str,
        args: dict[str, Any],
        agent_capabilities: AgentCapabilities,
        exec_ctx: AgentExecutionContext,
    ) -> ToolResult:
        """Authorize and execute a tool within an agent execution context."""
        # 1. Check cancellation / timeout before running the tool
        exec_ctx.check_constraints()

        # 2. Enforce Tool Permission Model
        PermissionVerifier.verify_tool_permission(agent_capabilities.allowed_tools, tool_name)

        tool = self._registry.get(tool_name)
        if not tool:
            raise ToolExecutionError(f"Tool '{tool_name}' not found in registry.")

        # 3. Publish tool start event
        from app.agents.events import AgentEvent, event_bus

        await event_bus.publish(
            AgentEvent(
                event_type="tool_started",
                agent_name=exec_ctx.context.session_id,  # session_id/agent context
                task_id=exec_ctx.context.task_id,
                payload={"tool_name": tool_name, "args": args},
            )
        )

        # 4. Execute tool
        start = time.perf_counter()
        result = await tool.run(**args)
        duration_ms = int((time.perf_counter() - start) * 1000)

        # 5. Publish tool completion event
        await event_bus.publish(
            AgentEvent(
                event_type="tool_completed",
                agent_name=exec_ctx.context.session_id,
                task_id=exec_ctx.context.task_id,
                payload={
                    "tool_name": tool_name,
                    "status": result.status,
                    "duration_ms": duration_ms,
                },
            )
        )

        # 6. Check constraints after tool execution
        exec_ctx.check_constraints()

        return result
