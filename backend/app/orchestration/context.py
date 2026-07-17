"""Execution context for a single workflow run.

ExecutionContext bundles the per-run configuration and shared services
so that nodes and the engine can access them without passing many
parameters individually (a form of dependency injection scoped to one run).

ExecutionContextFactory creates ExecutionContexts with appropriate defaults,
making them easy to construct in tests or via a DI container.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.agents.base import AgentConfiguration
from app.agents.prompts import PromptRegistry
from app.agents.providers import BaseLLMProvider, MockLLMProvider
from app.agents.tools import ToolExecutor
from app.orchestration.checkpointing import CheckpointManager, InMemoryCheckpointer
from app.orchestration.events import WorkflowEventBus, workflow_event_bus
from app.orchestration.metrics import WorkflowMetricsCollector, workflow_metrics
from app.orchestration.timeline import ExecutionTimeline


class WorkflowConfig(BaseModel):
    """Per-workflow configuration parameters."""

    model_config = {"arbitrary_types_allowed": True}

    workflow_timeout_seconds: float = Field(default=300.0)
    node_timeout_seconds: float = Field(default=60.0)
    max_retries_per_node: int = Field(default=3)
    retry_initial_delay: float = Field(default=1.0)
    retry_backoff_factor: float = Field(default=2.0)
    retry_max_delay: float = Field(default=30.0)

    # Routing thresholds
    verification_confidence_threshold: float = Field(default=0.6)
    critic_score_threshold: float = Field(default=0.7)
    retrieval_confidence_threshold: float = Field(default=0.5)
    quality_gate_max_attempts: int = Field(default=3)

    # Research loop guard
    max_research_retries: int = Field(default=2)
    max_writer_retries: int = Field(default=2)

    # Default agent model
    agent_model_name: str = Field(default="gemini/gemini-2.5-flash")
    agent_temperature: float = Field(default=0.1)

    # Enable/disable features
    checkpointing_enabled: bool = Field(default=True)
    human_approval_enabled: bool = Field(default=False)
    parallel_research_enabled: bool = Field(default=False)  # fan-out retrieval+web_search


class ExecutionContext:
    """Scoped execution context for a single workflow run.

    Contains all shared infrastructure services and per-run configuration.
    Passed to every node so they can use consistent services without globals.
    """

    def __init__(
        self,
        workflow_id: str,
        task_id: str,
        config: WorkflowConfig,
        provider: BaseLLMProvider,
        prompt_registry: PromptRegistry,
        event_bus: WorkflowEventBus,
        metrics_collector: WorkflowMetricsCollector,
        checkpoint_manager: CheckpointManager,
        tool_executor: ToolExecutor | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        self.workflow_id = workflow_id
        self.task_id = task_id
        self.config = config
        self.provider = provider
        self.prompt_registry = prompt_registry
        self.event_bus = event_bus
        self.metrics_collector = metrics_collector
        self.checkpoint_manager = checkpoint_manager
        self.tool_executor = tool_executor
        self.extra: dict[str, Any] = extra or {}
        self.created_at: datetime = datetime.now(UTC)
        self.timeline: ExecutionTimeline = ExecutionTimeline(
            workflow_id=workflow_id, task_id=task_id
        )
        # Per-run metrics
        self.metrics = metrics_collector.start(workflow_id=workflow_id, task_id=task_id)

    def build_agent_config(self, **overrides: Any) -> AgentConfiguration:
        """Create an AgentConfiguration from workflow defaults with overrides."""
        return AgentConfiguration(
            model_name=overrides.get("model_name", self.config.agent_model_name),
            temperature=overrides.get("temperature", self.config.agent_temperature),
            timeout_seconds=overrides.get("timeout_seconds", self.config.node_timeout_seconds),
            max_iterations=overrides.get("max_iterations", 10),
        )


class ExecutionContextFactory:
    """Factory that creates ExecutionContexts with injected dependencies.

    In production, wire this up in the DI container (app startup).
    In tests, inject mock providers and in-memory stores.
    """

    def __init__(
        self,
        provider: BaseLLMProvider | None = None,
        prompt_registry: PromptRegistry | None = None,
        event_bus: WorkflowEventBus | None = None,
        metrics_collector: WorkflowMetricsCollector | None = None,
        checkpoint_store: InMemoryCheckpointer | None = None,
        tool_executor: ToolExecutor | None = None,
        default_config: WorkflowConfig | None = None,
    ) -> None:
        self._provider = provider or MockLLMProvider()
        self._prompt_registry = prompt_registry or PromptRegistry()
        self._event_bus = event_bus or workflow_event_bus
        self._metrics_collector = metrics_collector or workflow_metrics
        self._checkpoint_store = checkpoint_store or InMemoryCheckpointer()
        self._checkpoint_manager = CheckpointManager(self._checkpoint_store)
        self._tool_executor = tool_executor
        self._default_config = default_config or WorkflowConfig()

    def create(
        self,
        task_id: str = "",
        workflow_id: str = "",
        config_override: WorkflowConfig | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ExecutionContext:
        """Create and return a new ExecutionContext for one workflow run."""
        wf_id = workflow_id or str(uuid.uuid4())
        t_id = task_id or str(uuid.uuid4())
        config = config_override or self._default_config

        return ExecutionContext(
            workflow_id=wf_id,
            task_id=t_id,
            config=config,
            provider=self._provider,
            prompt_registry=self._prompt_registry,
            event_bus=self._event_bus,
            metrics_collector=self._metrics_collector,
            checkpoint_manager=self._checkpoint_manager,
            tool_executor=self._tool_executor,
            extra=extra or {},
        )
