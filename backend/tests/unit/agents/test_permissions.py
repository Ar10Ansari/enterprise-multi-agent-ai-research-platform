import pytest

from app.agents.errors import AgentPermissionError, ToolPermissionError
from app.agents.permissions import AgentPermission, PermissionVerifier


def test_verify_tool_permission_allowed() -> None:
    allowed = ["web_search", "vector_search"]

    # Should succeed without raising exception
    PermissionVerifier.verify_tool_permission(allowed, "web_search")
    PermissionVerifier.verify_tool_permission(allowed, "vector_search")


def test_verify_tool_permission_wildcard() -> None:
    allowed = ["*"]

    # Wildcard permits any tool
    PermissionVerifier.verify_tool_permission(allowed, "any_random_tool")
    PermissionVerifier.verify_tool_permission(allowed, "delete_db")


def test_verify_tool_permission_denied() -> None:
    allowed = ["web_search"]

    with pytest.raises(ToolPermissionError) as exc_info:
        PermissionVerifier.verify_tool_permission(allowed, "vector_search")
    assert "not permitted to execute tool" in str(exc_info.value)


def test_verify_resource_permission_allowed() -> None:
    allowed_resources = [
        AgentPermission(resource="filesystem", action="read"),
        AgentPermission(resource="database", action="*"),
    ]

    # Explicit match
    PermissionVerifier.verify_resource_permission(
        allowed_resources, AgentPermission(resource="filesystem", action="read")
    )

    # Wildcard action match
    PermissionVerifier.verify_resource_permission(
        allowed_resources, AgentPermission(resource="database", action="write")
    )


def test_verify_resource_permission_denied() -> None:
    allowed_resources = [
        AgentPermission(resource="filesystem", action="read"),
    ]

    # Mismatch action
    with pytest.raises(AgentPermissionError):
        PermissionVerifier.verify_resource_permission(
            allowed_resources, AgentPermission(resource="filesystem", action="write")
        )

    # Mismatch resource
    with pytest.raises(AgentPermissionError):
        PermissionVerifier.verify_resource_permission(
            allowed_resources, AgentPermission(resource="internet", action="read")
        )
