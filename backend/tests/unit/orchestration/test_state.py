"""Unit tests for orchestration state model."""

from __future__ import annotations

import pytest

from app.orchestration.state import (
    NodeStatus,
    ResearchWorkflowState,
    WorkflowStatus,
    merge_state_updates,
)

pytestmark = pytest.mark.unit


class TestWorkflowStatus:
    def test_terminal_statuses(self):
        assert WorkflowStatus.COMPLETED.is_terminal
        assert WorkflowStatus.FAILED.is_terminal
        assert WorkflowStatus.CANCELLED.is_terminal

    def test_non_terminal_statuses(self):
        assert not WorkflowStatus.PENDING.is_terminal
        assert not WorkflowStatus.RUNNING.is_terminal
        assert not WorkflowStatus.PAUSED.is_terminal


class TestResearchWorkflowState:
    def test_default_state(self):
        state = ResearchWorkflowState()
        assert state.status == WorkflowStatus.PENDING
        assert state.retry_counts == {}
        assert state.total_prompt_tokens == 0

    def test_increment_retry(self):
        state = ResearchWorkflowState()
        assert state.increment_retry("research") == 1
        assert state.increment_retry("research") == 2
        assert state.get_retry_count("research") == 2

    def test_quality_gate_counter(self):
        state = ResearchWorkflowState()
        assert state.increment_quality_gate("final") == 1
        assert state.get_quality_gate_attempts("final") == 1

    def test_mark_node_lifecycle(self):
        state = ResearchWorkflowState()
        state.mark_node_running("planner")
        assert state.node_statuses["planner"] == NodeStatus.RUNNING

        state.mark_node_completed("planner")
        assert state.node_statuses["planner"] == NodeStatus.COMPLETED
        assert "planner" in state.completed_nodes

        state.mark_node_failed("research")
        assert state.node_statuses["research"] == NodeStatus.FAILED
        assert "research" in state.failed_nodes

    def test_accumulate_tokens(self):
        state = ResearchWorkflowState()
        state.accumulate_tokens(100, 50)
        state.accumulate_tokens(200, 75)
        assert state.total_prompt_tokens == 300
        assert state.total_completion_tokens == 125

    def test_all_evidence_aggregation(self):
        state = ResearchWorkflowState(
            research_findings=[{"claim": "A"}],
            retrieved_documents=[{"title": "B"}],
            web_search_results=[{"snippet": "C"}],
        )
        evidence = state.all_evidence()
        assert len(evidence) == 3

    def test_mark_node_completed_no_duplicate(self):
        state = ResearchWorkflowState()
        state.mark_node_completed("planner")
        state.mark_node_completed("planner")
        assert state.completed_nodes.count("planner") == 1


class TestMergeStateUpdates:
    def test_scalar_overwrite(self):
        state = ResearchWorkflowState(user_request="old")
        updated = merge_state_updates(state, {"user_request": "new"})
        assert updated.user_request == "new"

    def test_list_append(self):
        state = ResearchWorkflowState(research_findings=[{"a": 1}])
        updated = merge_state_updates(state, {"research_findings": [{"b": 2}]})
        assert len(updated.research_findings) == 2

    def test_dict_merge(self):
        state = ResearchWorkflowState(plan={"k1": "v1"})
        updated = merge_state_updates(state, {"plan": {"k2": "v2"}})
        assert updated.plan == {"k1": "v1", "k2": "v2"}

    def test_unknown_key_ignored(self):
        state = ResearchWorkflowState()
        updated = merge_state_updates(state, {"nonexistent_key": "value"})
        assert updated.user_request == ""  # unchanged
