"""Unit tests for the InMemoryCheckpointer and CheckpointManager."""

from __future__ import annotations

import pytest

from app.orchestration.checkpointing import (
    CheckpointManager,
    InMemoryCheckpointer,
    WorkflowCheckpoint,
)

pytestmark = pytest.mark.unit


class TestInMemoryCheckpointer:
    @pytest.fixture()
    def store(self) -> InMemoryCheckpointer:
        return InMemoryCheckpointer()

    @pytest.fixture()
    def checkpoint(self) -> WorkflowCheckpoint:
        return WorkflowCheckpoint(
            workflow_id="wf-1",
            task_id="task-1",
            node_name="planner",
            state_snapshot={"user_request": "test query"},
        )

    async def test_save_and_load_latest(self, store, checkpoint):
        await store.save(checkpoint)
        loaded = await store.load_latest("wf-1")
        assert loaded is not None
        assert loaded.checkpoint_id == checkpoint.checkpoint_id
        assert loaded.node_name == "planner"

    async def test_load_latest_empty(self, store):
        result = await store.load_latest("nonexistent")
        assert result is None

    async def test_load_by_id(self, store, checkpoint):
        await store.save(checkpoint)
        loaded = await store.load_by_id(checkpoint.checkpoint_id)
        assert loaded is not None
        assert loaded.workflow_id == "wf-1"

    async def test_load_by_unknown_id(self, store):
        result = await store.load_by_id("unknown-id")
        assert result is None

    async def test_sequence_ordering(self, store):
        cp1 = WorkflowCheckpoint(workflow_id="wf-1", task_id="t", node_name="n1", state_snapshot={})
        cp2 = WorkflowCheckpoint(workflow_id="wf-1", task_id="t", node_name="n2", state_snapshot={})
        await store.save(cp1)
        await store.save(cp2)

        latest = await store.load_latest("wf-1")
        assert latest is not None
        assert latest.node_name == "n2"

        all_cps = await store.list_checkpoints("wf-1")
        assert len(all_cps) == 2
        assert all_cps[0].sequence < all_cps[1].sequence

    async def test_delete_all(self, store, checkpoint):
        await store.save(checkpoint)
        await store.delete_all("wf-1")
        result = await store.load_latest("wf-1")
        assert result is None

    async def test_multiple_workflows_isolated(self, store):
        cp_a = WorkflowCheckpoint(
            workflow_id="wf-a", task_id="t", node_name="planner", state_snapshot={}
        )
        cp_b = WorkflowCheckpoint(
            workflow_id="wf-b", task_id="t", node_name="research", state_snapshot={}
        )
        await store.save(cp_a)
        await store.save(cp_b)

        assert (await store.load_latest("wf-a")).node_name == "planner"
        assert (await store.load_latest("wf-b")).node_name == "research"


class TestCheckpointManager:
    @pytest.fixture()
    def manager(self) -> CheckpointManager:
        return CheckpointManager(InMemoryCheckpointer())

    async def test_save_returns_checkpoint(self, manager):
        cp = await manager.save(
            workflow_id="wf-1",
            task_id="t-1",
            node_name="research",
            state_snapshot={"user_request": "q"},
        )
        assert cp.workflow_id == "wf-1"
        assert cp.node_name == "research"
        assert cp.checkpoint_id

    async def test_restore_after_save(self, manager):
        await manager.save("wf-1", "t-1", "research", {"x": 1})
        restored = await manager.restore("wf-1")
        assert restored is not None
        assert restored.state_snapshot == {"x": 1}

    async def test_restore_nonexistent_returns_none(self, manager):
        result = await manager.restore("wf-nonexistent")
        assert result is None

    async def test_restore_by_id(self, manager):
        cp = await manager.save("wf-1", "t-1", "writer", {"y": 2})
        restored = await manager.restore_by_id(cp.checkpoint_id)
        assert restored is not None
        assert restored.state_snapshot == {"y": 2}

    async def test_list_all(self, manager):
        await manager.save("wf-1", "t-1", "n1", {})
        await manager.save("wf-1", "t-1", "n2", {})
        checkpoints = await manager.list_all("wf-1")
        assert len(checkpoints) == 2
