"""Workflow metrics — per-execution and aggregate counters.

Tracks token usage, duration, node call counts, routing decisions,
and quality gate outcomes.  Designed to be a drop-in complement to
the per-agent metrics already tracked in app.agents.metrics.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.config.logging import get_logger

log = get_logger(__name__)


class NodeMetrics(BaseModel):
    """Execution metrics for a single node within a workflow run."""

    node_name: str
    call_count: int = Field(default=0)
    success_count: int = Field(default=0)
    failure_count: int = Field(default=0)
    retry_count: int = Field(default=0)
    total_duration_ms: int = Field(default=0)
    total_prompt_tokens: int = Field(default=0)
    total_completion_tokens: int = Field(default=0)

    @property
    def avg_duration_ms(self) -> float:
        return self.total_duration_ms / self.call_count if self.call_count else 0.0

    @property
    def total_tokens(self) -> int:
        return self.total_prompt_tokens + self.total_completion_tokens


class WorkflowMetrics(BaseModel):
    """Aggregate metrics for a single workflow execution."""

    workflow_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str = Field(default="")
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = Field(default=None)
    status: str = Field(default="RUNNING")

    total_duration_ms: int = Field(default=0)
    total_prompt_tokens: int = Field(default=0)
    total_completion_tokens: int = Field(default=0)

    node_metrics: dict[str, NodeMetrics] = Field(default_factory=dict)
    routing_decisions: list[dict[str, Any]] = Field(default_factory=list)
    quality_gate_results: list[dict[str, Any]] = Field(default_factory=list)

    retry_events: int = Field(default=0)
    fanout_events: int = Field(default=0)
    fanin_events: int = Field(default=0)
    human_approval_count: int = Field(default=0)

    @property
    def total_tokens(self) -> int:
        return self.total_prompt_tokens + self.total_completion_tokens

    def record_node_execution(
        self,
        node_name: str,
        duration_ms: int,
        success: bool,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        retried: bool = False,
    ) -> None:
        """Record metrics for a single node execution."""
        if node_name not in self.node_metrics:
            self.node_metrics[node_name] = NodeMetrics(node_name=node_name)
        m = self.node_metrics[node_name]
        m.call_count += 1
        if success:
            m.success_count += 1
        else:
            m.failure_count += 1
        if retried:
            m.retry_count += 1
        m.total_duration_ms += duration_ms
        m.total_prompt_tokens += prompt_tokens
        m.total_completion_tokens += completion_tokens

        # Accumulate into workflow totals
        self.total_duration_ms += duration_ms
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens

        log.info(
            "workflow.node.metrics",
            workflow_id=self.workflow_id,
            node_name=node_name,
            duration_ms=duration_ms,
            success=success,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

    def record_routing(self, source: str, target: str, reason: str) -> None:
        self.routing_decisions.append({"source": source, "target": target, "reason": reason})

    def record_quality_gate(
        self, gate_name: str, score: float, threshold: float, passed: bool
    ) -> None:
        self.quality_gate_results.append(
            {"gate": gate_name, "score": score, "threshold": threshold, "passed": passed}
        )

    def finalize(self, status: str) -> None:
        self.status = status
        self.completed_at = datetime.now(UTC)


class WorkflowMetricsCollector:
    """Registry of WorkflowMetrics keyed by workflow_id.

    Allows lookup of active and historical workflow metrics.
    """

    def __init__(self) -> None:
        self._store: dict[str, WorkflowMetrics] = {}

    def start(self, workflow_id: str, task_id: str) -> WorkflowMetrics:
        metrics = WorkflowMetrics(workflow_id=workflow_id, task_id=task_id)
        self._store[workflow_id] = metrics
        return metrics

    def get(self, workflow_id: str) -> WorkflowMetrics | None:
        return self._store.get(workflow_id)

    def get_all(self) -> dict[str, WorkflowMetrics]:
        return dict(self._store)

    def clear(self) -> None:
        self._store.clear()


# Module-level singleton
workflow_metrics = WorkflowMetricsCollector()
