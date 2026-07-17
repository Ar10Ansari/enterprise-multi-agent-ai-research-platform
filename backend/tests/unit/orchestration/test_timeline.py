"""Unit tests for the ExecutionTimeline."""

from __future__ import annotations

import time

import pytest

from app.orchestration.timeline import ExecutionTimeline, TimelineEventType

pytestmark = pytest.mark.unit


class TestExecutionTimeline:
    @pytest.fixture()
    def timeline(self) -> ExecutionTimeline:
        return ExecutionTimeline(workflow_id="wf-1", task_id="task-1")

    def test_record_workflow_start(self, timeline):
        timeline.record_workflow_start()
        events = timeline.events
        assert len(events) == 1
        assert events[0].event_type == TimelineEventType.WORKFLOW_START

    def test_record_node_lifecycle(self, timeline):
        timeline.record_node_start("planner")
        duration = timeline.record_node_complete("planner")
        assert duration >= 0

        completed = [e for e in timeline.events if e.event_type == TimelineEventType.NODE_COMPLETED]
        assert len(completed) == 1
        assert completed[0].node_name == "planner"

    def test_record_node_failed(self, timeline):
        timeline.record_node_start("research")
        timeline.record_node_failed("research", "Something went wrong")
        failed = [e for e in timeline.events if e.event_type == TimelineEventType.NODE_FAILED]
        assert len(failed) == 1
        assert failed[0].error == "Something went wrong"

    def test_completed_nodes_query(self, timeline):
        timeline.record_node_start("planner")
        timeline.record_node_complete("planner")
        timeline.record_node_start("research")
        timeline.record_node_complete("research")
        assert timeline.completed_nodes() == ["planner", "research"]

    def test_failed_nodes_query(self, timeline):
        timeline.record_node_start("writer")
        timeline.record_node_failed("writer", "error")
        assert "writer" in timeline.failed_nodes()

    def test_record_routing(self, timeline):
        timeline.record_routing("retrieval", "web_search", "low confidence")
        routing = [e for e in timeline.events if e.event_type == TimelineEventType.ROUTING]
        assert len(routing) == 1
        assert routing[0].metadata["target"] == "web_search"

    def test_record_quality_gate(self, timeline):
        timeline.record_quality_gate("final", 0.85, 0.7, True)
        gates = [e for e in timeline.events if e.event_type == TimelineEventType.QUALITY_GATE]
        assert len(gates) == 1
        assert gates[0].success is True

    def test_record_fanout_fanin(self, timeline):
        timeline.record_fanout(["retrieval", "web_search"])
        timeline.record_fanin(["retrieval", "web_search"])
        types = [e.event_type for e in timeline.events]
        assert TimelineEventType.FANOUT in types
        assert TimelineEventType.FANIN in types

    def test_record_checkpoint(self, timeline):
        timeline.record_checkpoint("cp-123")
        cps = [e for e in timeline.events if e.event_type == TimelineEventType.CHECKPOINT]
        assert len(cps) == 1
        assert cps[0].metadata["checkpoint_id"] == "cp-123"

    def test_record_human_approval(self, timeline):
        timeline.record_human_approval("human_approval", approved=True)
        approvals = [e for e in timeline.events if e.event_type == TimelineEventType.HUMAN_APPROVAL]
        assert approvals[0].metadata["approved"] is True

    def test_node_duration_ms(self, timeline):
        timeline.record_node_start("critic")
        time.sleep(0.01)
        timeline.record_node_complete("critic")
        dur = timeline.node_duration_ms("critic")
        assert dur is not None
        assert dur >= 10

    def test_to_dict_serializable(self, timeline):
        timeline.record_workflow_start()
        d = timeline.to_dict()
        assert d["workflow_id"] == "wf-1"
        assert isinstance(d["events"], list)
        assert isinstance(d["total_elapsed_ms"], int)

    def test_workflow_end_success(self, timeline):
        timeline.record_workflow_start()
        timeline.record_workflow_end(success=True)
        end = [e for e in timeline.events if e.event_type == TimelineEventType.WORKFLOW_END]
        assert end[0].success is True

    def test_workflow_end_failure(self, timeline):
        timeline.record_workflow_end(success=False, error="timeout")
        end = [e for e in timeline.events if e.event_type == TimelineEventType.WORKFLOW_END]
        assert end[0].error == "timeout"
