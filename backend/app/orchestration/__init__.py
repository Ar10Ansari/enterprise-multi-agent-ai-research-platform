"""LangGraph Orchestration Engine for the Enterprise Multi-Agent Research Platform.

This package implements the full workflow orchestration layer:
- LangGraph state definition and reducers
- Graph builder and compiler
- Workflow engine with lifecycle management
- Agent router and conditional routing
- Parallel fan-out/fan-in execution
- Retry loops, timeout, and cancellation handling
- Human approval nodes and quality gates
- State persistence and checkpointing
- Interrupt/resume support
- Execution timeline, audit trail, and metrics
- Dependency injection container
"""

from __future__ import annotations

from app.orchestration.checkpointing import (
    CheckpointManager,
    InMemoryCheckpointer,
    WorkflowCheckpoint,
)
from app.orchestration.context import ExecutionContext, ExecutionContextFactory
from app.orchestration.engine import WorkflowEngine, WorkflowEngineConfig
from app.orchestration.errors import (
    GraphCompilationError,
    HumanApprovalRequired,
    OrchestrationError,
    QualityGateFailure,
    WorkflowCancelled,
    WorkflowTimeoutError,
)
from app.orchestration.events import (
    WorkflowEvent,
    WorkflowEventBus,
    WorkflowEventType,
    workflow_event_bus,
)
from app.orchestration.graph import ResearchGraphBuilder, compile_research_graph
from app.orchestration.metrics import WorkflowMetrics, WorkflowMetricsCollector, workflow_metrics
from app.orchestration.nodes import (
    CitationNode,
    CriticNode,
    HumanApprovalNode,
    PlannerNode,
    QualityGateNode,
    ResearchNode,
    RetrievalNode,
    VerificationNode,
    WebSearchNode,
    WriterNode,
)
from app.orchestration.routing import (
    ConditionalRouter,
    ResearchWorkflowRouter,
    RoutingDecision,
)
from app.orchestration.state import (
    NodeStatus,
    ResearchWorkflowState,
    WorkflowStatus,
    merge_state_updates,
)
from app.orchestration.timeline import ExecutionTimeline, TimelineEvent, TimelineEventType

__all__ = [
    # Checkpointing
    "CheckpointManager",
    # Nodes
    "CitationNode",
    # Routing
    "ConditionalRouter",
    "CriticNode",
    # Context
    "ExecutionContext",
    "ExecutionContextFactory",
    # Timeline
    "ExecutionTimeline",
    # Errors
    "GraphCompilationError",
    "HumanApprovalNode",
    "HumanApprovalRequired",
    "InMemoryCheckpointer",
    # State
    "NodeStatus",
    "OrchestrationError",
    "PlannerNode",
    "QualityGateFailure",
    "QualityGateNode",
    # Graph
    "ResearchGraphBuilder",
    "ResearchNode",
    "ResearchWorkflowRouter",
    "ResearchWorkflowState",
    "RetrievalNode",
    "RoutingDecision",
    "TimelineEvent",
    "TimelineEventType",
    "VerificationNode",
    "WebSearchNode",
    "WorkflowCancelled",
    "WorkflowCheckpoint",
    # Engine
    "WorkflowEngine",
    "WorkflowEngineConfig",
    # Events
    "WorkflowEvent",
    "WorkflowEventBus",
    "WorkflowEventType",
    # Metrics
    "WorkflowMetrics",
    "WorkflowMetricsCollector",
    "WorkflowStatus",
    "WorkflowTimeoutError",
    "WriterNode",
    "compile_research_graph",
    "merge_state_updates",
    "workflow_event_bus",
    "workflow_metrics",
]
