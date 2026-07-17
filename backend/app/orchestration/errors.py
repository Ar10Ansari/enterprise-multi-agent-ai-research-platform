"""Orchestration-layer error hierarchy.

All orchestration errors are subclasses of OrchestrationError.
They carry structured context to enable precise debugging and recovery.
"""

from __future__ import annotations

from typing import Any


class OrchestrationError(Exception):
    """Base class for all workflow/orchestration errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: dict[str, Any] = details or {}


class GraphCompilationError(OrchestrationError):
    """Raised when the LangGraph graph cannot be compiled."""


class WorkflowTimeoutError(OrchestrationError):
    """Raised when the overall workflow execution exceeds its deadline."""


class WorkflowCancelled(OrchestrationError):
    """Raised when the workflow is explicitly cancelled by the caller."""


class HumanApprovalRequired(OrchestrationError):
    """Raised (as a signal) when a human-approval node requires human input.

    Not a terminal failure — the workflow can be resumed after approval.
    """

    def __init__(self, task_id: str, node_name: str, context: dict[str, Any]) -> None:
        super().__init__(
            f"Human approval required at node '{node_name}' for task '{task_id}'.",
            details={"task_id": task_id, "node_name": node_name, "approval_context": context},
        )
        self.task_id = task_id
        self.node_name = node_name
        self.approval_context = context


class QualityGateFailure(OrchestrationError):
    """Raised when a quality gate rejects output that cannot be improved further."""

    def __init__(self, gate_name: str, score: float, threshold: float, attempts: int) -> None:
        super().__init__(
            f"Quality gate '{gate_name}' failed after {attempts} attempt(s). "
            f"Score {score:.2f} is below threshold {threshold:.2f}.",
            details={
                "gate_name": gate_name,
                "score": score,
                "threshold": threshold,
                "attempts": attempts,
            },
        )
        self.gate_name = gate_name
        self.score = score
        self.threshold = threshold
        self.attempts = attempts


class CheckpointError(OrchestrationError):
    """Raised when checkpoint save/load operations fail."""


class NodeExecutionError(OrchestrationError):
    """Raised when a workflow node fails beyond its retry budget."""

    def __init__(self, node_name: str, cause: Exception) -> None:
        super().__init__(
            f"Node '{node_name}' failed: {cause}",
            details={"node_name": node_name, "cause": str(cause)},
        )
        self.node_name = node_name
        self.cause = cause
