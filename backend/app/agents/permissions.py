"""Permission model for regulating agent actions and tool execution."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.agents.errors import AgentPermissionError, ToolPermissionError


class AgentPermission(BaseModel):
    """Represents a specific permission boundary for an agent."""

    resource: str = Field(min_length=1)  # e.g., "internet", "db", "filesystem"
    action: str = Field(default="read")  # e.g., "read", "write", "execute"


class PermissionVerifier:
    """Verifies agent and tool permissions against agent capabilities and bounds."""

    @staticmethod
    def verify_tool_permission(allowed_tools: list[str], tool_name: str) -> None:
        """Verify if the agent has permissions to invoke the given tool.

        Raises ToolPermissionError if not allowed.
        """
        # If wildcard is in allowed_tools, permit all tools
        if "*" in allowed_tools:
            return

        if tool_name not in allowed_tools:
            raise ToolPermissionError(
                f"Access denied: Agent is not permitted to execute tool '{tool_name}'."
            )

    @staticmethod
    def verify_resource_permission(
        allowed_resources: list[AgentPermission],
        required_resource: AgentPermission,
    ) -> None:
        """Verify if the agent has permissions to access a resource.

        Raises AgentPermissionError if not allowed.
        """
        for perm in allowed_resources:
            if perm.resource == required_resource.resource and (
                perm.action == required_resource.action or perm.action == "*"
            ):
                return

        raise AgentPermissionError(
            f"Access denied: Agent lacks permission to "
            f"'{required_resource.action}' resource '{required_resource.resource}'."
        )
