"""Agent SDK interfaces and classes for the Enterprise Multi-Agent AI Research Platform."""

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
    AgentConfigurationError,
    AgentError,
    AgentExecutionError,
    AgentPermissionError,
    AgentRegistryError,
    AgentTimeoutError,
    ProviderError,
    ToolExecutionError,
    ToolPermissionError,
)
from app.agents.events import AgentEvent, EventBus, event_bus
from app.agents.metrics import (
    AgentLogger,
    AgentMetricsCollector,
    AgentPerformanceMetrics,
    metrics_collector,
)
from app.agents.permissions import AgentPermission, PermissionVerifier
from app.agents.policies import RetryPolicy, apply_retry_policy
from app.agents.prompts import PromptRegistry, PromptTemplate
from app.agents.providers import (
    BaseLLMProvider,
    GeminiProvider,
    LiteLLMProvider,
    LLMMessage,
    LLMResponse,
    MockLLMProvider,
)
from app.agents.registry import (
    AgentFactory,
    AgentLoader,
    AgentRegistry,
    agent_registry,
)
from app.agents.specialized import (
    BaseSpecializedAgent,
    CitationAgent,
    CriticAgent,
    PlannerAgent,
    ResearchAgent,
    RetrievalAgent,
    VerificationAgent,
    WebSearchAgent,
    WriterAgent,
)
from app.agents.tools import BaseTool, ToolExecutor, ToolRegistry, ToolResult

# Register specialized agents safely
if "planner" not in agent_registry.list_agents():
    agent_registry.register("planner", PlannerAgent)
if "researcher" not in agent_registry.list_agents():
    agent_registry.register("researcher", ResearchAgent)
if "retriever" not in agent_registry.list_agents():
    agent_registry.register("retriever", RetrievalAgent)
if "web_searcher" not in agent_registry.list_agents():
    agent_registry.register("web_searcher", WebSearchAgent)
if "verifier" not in agent_registry.list_agents():
    agent_registry.register("verifier", VerificationAgent)
if "critic" not in agent_registry.list_agents():
    agent_registry.register("critic", CriticAgent)
if "writer" not in agent_registry.list_agents():
    agent_registry.register("writer", WriterAgent)
if "citation_manager" not in agent_registry.list_agents():
    agent_registry.register("citation_manager", CitationAgent)

__all__ = [
    "AgentCancellationError",
    "AgentCapabilities",
    "AgentConfiguration",
    "AgentConfigurationError",
    "AgentContext",
    "AgentError",
    "AgentEvent",
    "AgentExecutionContext",
    "AgentExecutionError",
    "AgentFactory",
    "AgentLoader",
    "AgentLogger",
    "AgentMetadata",
    "AgentMetricsCollector",
    "AgentPerformanceMetrics",
    "AgentPermission",
    "AgentPermissionError",
    "AgentRegistry",
    "AgentRegistryError",
    "AgentResult",
    "AgentState",
    "AgentTimeoutError",
    "BaseAgent",
    "BaseLLMProvider",
    "BaseSpecializedAgent",
    "BaseTool",
    "CitationAgent",
    "CriticAgent",
    "EventBus",
    "GeminiProvider",
    "LLMMessage",
    "LLMResponse",
    "LiteLLMProvider",
    "MockLLMProvider",
    "PermissionVerifier",
    "PlannerAgent",
    "PromptRegistry",
    "PromptTemplate",
    "ProviderError",
    "ResearchAgent",
    "RetrievalAgent",
    "RetryPolicy",
    "ToolExecutionError",
    "ToolExecutor",
    "ToolPermissionError",
    "ToolRegistry",
    "ToolResult",
    "VerificationAgent",
    "WebSearchAgent",
    "WriterAgent",
    "agent_registry",
    "apply_retry_policy",
    "event_bus",
    "metrics_collector",
]
