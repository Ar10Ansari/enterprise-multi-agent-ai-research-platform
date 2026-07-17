"""AgentError hierarchy for the enterprise agent framework."""

from __future__ import annotations


class AgentError(Exception):
    """Base exception for all agent-related errors."""

    def __init__(self, message: str, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class AgentConfigurationError(AgentError):
    """Raised when an agent is configured invalidly."""

    pass


class AgentExecutionError(AgentError):
    """Base class for runtime errors during agent execution."""

    pass


class AgentTimeoutError(AgentExecutionError):
    """Raised when agent execution exceeds the configured timeout."""

    pass


class AgentCancellationError(AgentExecutionError):
    """Raised when agent execution is explicitly cancelled."""

    pass


class AgentPermissionError(AgentExecutionError):
    """Raised when an agent violates access control or permissions."""

    pass


class ToolPermissionError(AgentPermissionError):
    """Raised when an agent tries to execute a tool it doesn't have permission for."""

    pass


class ProviderError(AgentExecutionError):
    """Raised when an LLM provider fails (e.g., API error, rate limit)."""

    pass


class ToolExecutionError(AgentExecutionError):
    """Raised when a tool execution fails during agent invocation."""

    pass


class AgentRegistryError(AgentError):
    """Raised when registration, loading, or factory creation fails."""

    pass
