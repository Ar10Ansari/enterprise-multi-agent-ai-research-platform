"""LangGraph State definition for the Research Workflow.

The ResearchWorkflowState is the single source of truth that flows through
every node in the graph.  LangGraph accumulates state updates via ``Annotated``
reducers so that each node only needs to return the fields it mutates.

Design principles:
- All fields have sensible defaults so the state is always valid.
- Retry counters, routing metadata, and quality scores live here so routing
  decisions are fully deterministic given the same state.
- ``merge_state_updates`` is the canonical reducer applied by LangGraph.
"""

from __future__ import annotations

import operator
from enum import StrEnum
from typing import Annotated, Any

from pydantic import BaseModel, Field


class WorkflowStatus(StrEnum):
    """Overall lifecycle status of a workflow execution."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"  # waiting for human approval
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

    @property
    def is_terminal(self) -> bool:
        return self in (
            WorkflowStatus.COMPLETED,
            WorkflowStatus.FAILED,
            WorkflowStatus.CANCELLED,
        )


class NodeStatus(StrEnum):
    """Execution status of a single graph node run."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


def _merge_node_statuses(a: dict[str, str], b: dict[str, str]) -> dict[str, str]:
    return {**a, **b}


def _merge_completed_nodes(a: list[str], b: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in a + b:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def merge_state_updates(
    current: ResearchWorkflowState,
    update: dict[str, Any],
) -> ResearchWorkflowState:
    """Apply a partial update dict to the current state, returning a new instance.

    This is used by the WorkflowEngine when manually merging node outputs.
    LangGraph itself uses the ``Annotated`` reducers defined on the TypedDict.
    """
    current_dict = current.model_dump()
    for key, value in update.items():
        if key not in current_dict:
            continue
        existing = current_dict[key]
        if isinstance(existing, list) and isinstance(value, list):
            try:
                current_dict[key] = _merge_completed_nodes(existing, value)
            except TypeError:
                current_dict[key] = existing + value
        elif isinstance(existing, dict) and isinstance(value, dict):
            current_dict[key] = {**existing, **value}
        else:
            current_dict[key] = value
    return ResearchWorkflowState(**current_dict)


class ResearchWorkflowState(BaseModel):
    """The complete mutable state of the research workflow.

    Each field represents data produced and consumed by the workflow nodes.
    Scalar fields are simple overwrites; list/dict fields use append/merge semantics
    so LangGraph's StateGraph can compose partial updates from parallel nodes.

    Routing metadata:
    - ``retry_counts``: per-node retry counter used for loop guards.
    - ``verification_passed``: drives the post-verification conditional edge.
    - ``critic_score``: drives the post-critic conditional edge.
    - ``retrieval_confidence``: drives retrieval-vs-web-search conditional edge.
    - ``web_search_failed``: fallback flag when web search is unavailable.
    - ``human_approval_pending``: set by HumanApprovalNode to pause the graph.
    - ``human_approved``: set externally to resume after pause.
    - ``quality_gate_attempts``: per-gate attempt counter for loop guards.
    """

    model_config = {"arbitrary_types_allowed": True}

    # ── Workflow metadata ────────────────────────────────────────────────────
    workflow_id: str = Field(default="")
    task_id: str = Field(default="")
    session_id: str = Field(default="")
    status: WorkflowStatus = Field(default=WorkflowStatus.PENDING)
    error_message: str | None = Field(default=None)

    # ── Input ────────────────────────────────────────────────────────────────
    user_request: str = Field(default="")

    # ── Planner outputs ──────────────────────────────────────────────────────
    plan: dict[str, Any] = Field(default_factory=dict)
    tasks: list[dict[str, Any]] = Field(default_factory=list)
    dependency_graph: dict[str, Any] = Field(default_factory=dict)
    priorities: list[str] = Field(default_factory=list)

    # ── Research outputs ─────────────────────────────────────────────────────
    research_findings: list[dict[str, Any]] = Field(default_factory=list)
    structured_research: dict[str, Any] = Field(default_factory=dict)
    research_reasoning: str = Field(default="")

    # ── Retrieval outputs ────────────────────────────────────────────────────
    retrieved_documents: list[dict[str, Any]] = Field(default_factory=list)
    retrieval_confidence: float = Field(default=0.0)
    retrieval_query: str = Field(default="")

    # ── Web search outputs ───────────────────────────────────────────────────
    web_search_results: list[dict[str, Any]] = Field(default_factory=list)
    web_search_failed: bool = Field(default=False)

    # ── Verification outputs ─────────────────────────────────────────────────
    verification_passed: bool = Field(default=False)
    confidence_score: float = Field(default=0.0)
    conflicts: list[dict[str, Any]] = Field(default_factory=list)
    cross_validated_evidence: list[dict[str, Any]] = Field(default_factory=list)

    # ── Critic outputs ───────────────────────────────────────────────────────
    critic_score: float = Field(default=0.0)
    hallucinations: list[dict[str, Any]] = Field(default_factory=list)
    improvement_recommendations: list[str] = Field(default_factory=list)

    # ── Writer outputs ───────────────────────────────────────────────────────
    draft_report: dict[str, Any] = Field(default_factory=dict)
    report_markdown: str = Field(default="")
    report_html: str = Field(default="")

    # ── Citation outputs ─────────────────────────────────────────────────────
    citations: list[dict[str, Any]] = Field(default_factory=list)
    document_with_citations: str = Field(default="")

    # ── Final report ─────────────────────────────────────────────────────────
    final_report: dict[str, Any] = Field(default_factory=dict)

    # ── Routing / control signals ────────────────────────────────────────────
    retry_counts: dict[str, int] = Field(default_factory=dict)
    quality_gate_attempts: dict[str, int] = Field(default_factory=dict)
    human_approval_pending: bool = Field(default=False)
    human_approved: bool = Field(default=False)
    human_approval_context: dict[str, Any] = Field(default_factory=dict)

    # ── Node execution history ───────────────────────────────────────────────
    node_statuses: Annotated[dict[str, str], _merge_node_statuses] = Field(
        default_factory=dict
    )  # node → NodeStatus
    completed_nodes: Annotated[list[str], _merge_completed_nodes] = Field(default_factory=list)
    failed_nodes: Annotated[list[str], _merge_completed_nodes] = Field(default_factory=list)

    # ── Telemetry accumulators ───────────────────────────────────────────────
    total_prompt_tokens: Annotated[int, operator.add] = Field(default=0)
    total_completion_tokens: Annotated[int, operator.add] = Field(default=0)
    total_duration_ms: int = Field(default=0)
    node_durations_ms: dict[str, int] = Field(default_factory=dict)

    def increment_retry(self, node_name: str) -> int:
        """Increment and return the retry counter for the given node."""
        count = self.retry_counts.get(node_name, 0) + 1
        self.retry_counts[node_name] = count
        return count

    def get_retry_count(self, node_name: str) -> int:
        return self.retry_counts.get(node_name, 0)

    def increment_quality_gate(self, gate_name: str) -> int:
        count = self.quality_gate_attempts.get(gate_name, 0) + 1
        self.quality_gate_attempts[gate_name] = count
        return count

    def get_quality_gate_attempts(self, gate_name: str) -> int:
        return self.quality_gate_attempts.get(gate_name, 0)

    def mark_node_running(self, node_name: str) -> None:
        self.node_statuses[node_name] = NodeStatus.RUNNING

    def mark_node_completed(self, node_name: str) -> None:
        self.node_statuses[node_name] = NodeStatus.COMPLETED
        if node_name not in self.completed_nodes:
            self.completed_nodes.append(node_name)

    def mark_node_failed(self, node_name: str) -> None:
        self.node_statuses[node_name] = NodeStatus.FAILED
        if node_name not in self.failed_nodes:
            self.failed_nodes.append(node_name)

    def accumulate_tokens(self, prompt: int, completion: int) -> None:
        self.total_prompt_tokens += prompt
        self.total_completion_tokens += completion

    def all_evidence(self) -> list[dict[str, Any]]:
        """Aggregate evidence from research, retrieval, and web search."""
        evidence: list[dict[str, Any]] = []
        evidence.extend(self.research_findings)
        evidence.extend(self.retrieved_documents)
        evidence.extend(self.web_search_results)
        return evidence
