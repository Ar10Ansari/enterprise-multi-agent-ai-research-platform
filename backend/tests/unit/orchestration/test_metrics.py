"""Unit tests for WorkflowMetrics and WorkflowMetricsCollector."""

from __future__ import annotations

import pytest

from app.orchestration.metrics import (
    NodeMetrics,
    WorkflowMetrics,
    WorkflowMetricsCollector,
)

pytestmark = pytest.mark.unit


class TestNodeMetrics:
    def test_avg_duration_zero_calls(self):
        m = NodeMetrics(node_name="test")
        assert m.avg_duration_ms == 0.0

    def test_avg_duration_with_calls(self):
        m = NodeMetrics(node_name="test", call_count=2, total_duration_ms=200)
        assert m.avg_duration_ms == 100.0

    def test_total_tokens(self):
        m = NodeMetrics(
            node_name="t",
            total_prompt_tokens=100,
            total_completion_tokens=50,
        )
        assert m.total_tokens == 150


class TestWorkflowMetrics:
    @pytest.fixture()
    def metrics(self) -> WorkflowMetrics:
        return WorkflowMetrics(workflow_id="wf-1", task_id="t-1")

    def test_record_node_success(self, metrics):
        metrics.record_node_execution("planner", 100, True, 50, 25)
        node = metrics.node_metrics["planner"]
        assert node.success_count == 1
        assert node.failure_count == 0
        assert node.total_duration_ms == 100
        assert metrics.total_prompt_tokens == 50
        assert metrics.total_completion_tokens == 25

    def test_record_node_failure(self, metrics):
        metrics.record_node_execution("research", 50, False, 0, 0)
        node = metrics.node_metrics["research"]
        assert node.failure_count == 1
        assert node.success_count == 0

    def test_record_node_retry(self, metrics):
        metrics.record_node_execution("writer", 80, True, 30, 20, retried=True)
        node = metrics.node_metrics["writer"]
        assert node.retry_count == 1

    def test_accumulates_across_nodes(self, metrics):
        metrics.record_node_execution("planner", 100, True, 50, 25)
        metrics.record_node_execution("research", 200, True, 100, 50)
        assert metrics.total_prompt_tokens == 150
        assert metrics.total_completion_tokens == 75
        assert metrics.total_duration_ms == 300

    def test_record_routing(self, metrics):
        metrics.record_routing("retrieval", "web_search", "low confidence")
        assert len(metrics.routing_decisions) == 1
        assert metrics.routing_decisions[0]["target"] == "web_search"

    def test_record_quality_gate(self, metrics):
        metrics.record_quality_gate("final", 0.85, 0.7, True)
        assert len(metrics.quality_gate_results) == 1
        assert metrics.quality_gate_results[0]["passed"] is True

    def test_finalize(self, metrics):
        metrics.finalize("COMPLETED")
        assert metrics.status == "COMPLETED"
        assert metrics.completed_at is not None

    def test_total_tokens_property(self, metrics):
        metrics.record_node_execution("n", 10, True, 100, 50)
        assert metrics.total_tokens == 150


class TestWorkflowMetricsCollector:
    @pytest.fixture()
    def collector(self) -> WorkflowMetricsCollector:
        c = WorkflowMetricsCollector()
        return c

    def test_start_creates_metrics(self, collector):
        m = collector.start("wf-1", "t-1")
        assert m.workflow_id == "wf-1"
        assert m.task_id == "t-1"

    def test_get_existing(self, collector):
        collector.start("wf-1", "t-1")
        m = collector.get("wf-1")
        assert m is not None

    def test_get_nonexistent_returns_none(self, collector):
        assert collector.get("unknown") is None

    def test_get_all(self, collector):
        collector.start("wf-1", "t-1")
        collector.start("wf-2", "t-2")
        all_m = collector.get_all()
        assert len(all_m) == 2

    def test_clear(self, collector):
        collector.start("wf-1", "t-1")
        collector.clear()
        assert collector.get("wf-1") is None
