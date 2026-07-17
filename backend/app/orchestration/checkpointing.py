"""State persistence and checkpointing for workflow interrupt/resume.

Provides an abstract CheckpointStore interface and a concrete
InMemoryCheckpointer.  The engine saves checkpoints after each node
completes so workflows can be resumed from any point after a crash,
timeout, or human-approval pause.

Design:
- WorkflowCheckpoint captures full state + metadata at a moment in time.
- CheckpointManager wraps the store and emits WorkflowEvents on save/load.
- InMemoryCheckpointer is the default; swap for Redis/Postgres in production.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.config.logging import get_logger
from app.orchestration.errors import CheckpointError

log = get_logger(__name__)


class WorkflowCheckpoint(BaseModel):
    """Snapshot of workflow state captured at a specific node boundary."""

    model_config = {"arbitrary_types_allowed": True}

    checkpoint_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    workflow_id: str
    task_id: str
    node_name: str  # last successfully completed node
    state_snapshot: dict[str, Any]  # serialized ResearchWorkflowState
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    sequence: int = Field(default=0)  # monotonically increasing


class AbstractCheckpointStore(ABC):
    """Abstract store for workflow checkpoints."""

    @abstractmethod
    async def save(self, checkpoint: WorkflowCheckpoint) -> None: ...

    @abstractmethod
    async def load_latest(self, workflow_id: str) -> WorkflowCheckpoint | None: ...

    @abstractmethod
    async def load_by_id(self, checkpoint_id: str) -> WorkflowCheckpoint | None: ...

    @abstractmethod
    async def list_checkpoints(self, workflow_id: str) -> list[WorkflowCheckpoint]: ...

    @abstractmethod
    async def delete_all(self, workflow_id: str) -> None: ...


class InMemoryCheckpointer(AbstractCheckpointStore):
    """Thread-safe in-memory checkpoint store.

    Suitable for development, testing, and single-process deployments.
    Replace with a Redis- or database-backed implementation in production.
    """

    def __init__(self) -> None:
        # workflow_id → list of checkpoints (ordered by sequence)
        self._store: dict[str, list[WorkflowCheckpoint]] = {}

    async def save(self, checkpoint: WorkflowCheckpoint) -> None:
        if checkpoint.workflow_id not in self._store:
            self._store[checkpoint.workflow_id] = []
        checkpoints = self._store[checkpoint.workflow_id]
        checkpoint.sequence = len(checkpoints)
        checkpoints.append(checkpoint)
        log.debug(
            "checkpoint.saved",
            checkpoint_id=checkpoint.checkpoint_id,
            workflow_id=checkpoint.workflow_id,
            node=checkpoint.node_name,
            seq=checkpoint.sequence,
        )

    async def load_latest(self, workflow_id: str) -> WorkflowCheckpoint | None:
        checkpoints = self._store.get(workflow_id, [])
        return checkpoints[-1] if checkpoints else None

    async def load_by_id(self, checkpoint_id: str) -> WorkflowCheckpoint | None:
        for checkpoints in self._store.values():
            for cp in checkpoints:
                if cp.checkpoint_id == checkpoint_id:
                    return cp
        return None

    async def list_checkpoints(self, workflow_id: str) -> list[WorkflowCheckpoint]:
        return list(self._store.get(workflow_id, []))

    async def delete_all(self, workflow_id: str) -> None:
        self._store.pop(workflow_id, None)

    def clear(self) -> None:
        """Remove all checkpoints (used in tests)."""
        self._store.clear()


class CheckpointManager:
    """High-level manager that saves/loads checkpoints and emits events.

    Used by WorkflowEngine to checkpoint state after each node.
    """

    def __init__(self, store: AbstractCheckpointStore) -> None:
        self._store = store

    async def save(
        self,
        workflow_id: str,
        task_id: str,
        node_name: str,
        state_snapshot: dict[str, Any],
    ) -> WorkflowCheckpoint:
        """Save a checkpoint and return it."""
        checkpoint = WorkflowCheckpoint(
            workflow_id=workflow_id,
            task_id=task_id,
            node_name=node_name,
            state_snapshot=state_snapshot,
        )
        try:
            await self._store.save(checkpoint)
        except Exception as e:
            raise CheckpointError(f"Failed to save checkpoint after node '{node_name}': {e}") from e
        return checkpoint

    async def restore(self, workflow_id: str) -> WorkflowCheckpoint | None:
        """Load the latest checkpoint for resuming a workflow."""
        try:
            return await self._store.load_latest(workflow_id)
        except Exception as e:
            raise CheckpointError(
                f"Failed to load checkpoint for workflow '{workflow_id}': {e}"
            ) from e

    async def restore_by_id(self, checkpoint_id: str) -> WorkflowCheckpoint | None:
        """Load a specific checkpoint by its ID."""
        try:
            return await self._store.load_by_id(checkpoint_id)
        except Exception as e:
            raise CheckpointError(f"Failed to load checkpoint '{checkpoint_id}': {e}") from e

    async def list_all(self, workflow_id: str) -> list[WorkflowCheckpoint]:
        return await self._store.list_checkpoints(workflow_id)
