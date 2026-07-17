"""Unit tests for WorkflowEngine using MockLLMProvider.

These tests run the full LangGraph engine with a mock LLM so no real
API calls are made.  Each agent returns structured JSON via MockLLMProvider.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any
from unittest.mock import patch

import pytest

from app.agents.providers import MockLLMProvider
from app.orchestration.checkpointing import InMemoryCheckpointer
from app.orchestration.context import ExecutionContextFactory, WorkflowConfig
from app.orchestration.engine import WorkflowEngine
from app.orchestration.errors import (
    HumanApprovalRequired,
    NodeExecutionError,
    WorkflowCancelled,
    WorkflowTimeoutError,
)
from app.orchestration.events import WorkflowEventBus, WorkflowEventType
from app.orchestration.metrics import WorkflowMetricsCollector
from app.orchestration.state import WorkflowStatus

pytestmark = pytest.mark.unit

# ── Fixtures ──────────────────────────────────────────────────────────────────


def _json_response(data: dict[str, Any]) -> str:
    return json.dumps(data)


def _make_mock_provider() -> MockLLMProvider:
    """Create a MockLLMProvider that returns valid JSON for every agent."""
    # JSON fallback used when the responses list is exhausted
    fallback = _json_response(
        {
            "tasks": [],
            "dependency_graph": {},
            "priorities": [],
            "findings": [],
            "structured_research": {"title": "T", "sections": []},
            "results": [],
            "query": "q",
            "conflicts": [],
            "confidence_score": 0.85,
            "cross_validated_evidence": [],
            "hallucinations": [],
            "factual_score": 0.9,
            "improvement_recommendations": [],
            "markdown": "# Report",
            "json": {"title": "T", "summary": "S", "sections": []},
            "html": "<h1>Report</h1>",
            "citations": [],
            "document_with_citations": "# Report",
            "reasoning": "...",
        }
    )
    return MockLLMProvider(
        default_response=fallback,
        responses=[
            # PlannerAgent
            _json_response(
                {
                    "tasks": [
                        {
                            "id": "t1",
                            "description": "Research AI",
                            "priority": "high",
                            "dependencies": [],
                        }
                    ],
                    "dependency_graph": {},
                    "priorities": ["t1"],
                }
            ),
            # ResearchAgent
            _json_response(
                {
                    "reasoning": "Step 1...",
                    "findings": [
                        {
                            "claim": "AI is transforming industry",
                            "evidence": "Source X",
                            "confidence": "high",
                        }
                    ],
                    "structured_research": {
                        "title": "AI Research",
                        "sections": [{"heading": "Intro", "content": "..."}],
                    },
                }
            ),
            # RetrievalAgent
            _json_response(
                {
                    "results": [
                        {"title": "Doc A", "content": "content", "score": 0.9, "source": "local"}
                    ],
                    "query": "AI",
                }
            ),
            # VerificationAgent
            _json_response(
                {
                    "conflicts": [],
                    "confidence_score": 0.85,
                    "cross_validated_evidence": [
                        {"claim": "AI is transforming", "verified": True, "sources": ["src"]}
                    ],
                }
            ),
            # WriterAgent
            _json_response(
                {
                    "markdown": "# AI Research Report\n\nContent here.",
                    "json": {"title": "AI Research", "summary": "AI is big", "sections": []},
                    "html": "<h1>AI Research</h1>",
                }
            ),
            # CriticAgent
            _json_response(
                {
                    "hallucinations": [],
                    "factual_score": 0.9,
                    "improvement_recommendations": [],
                }
            ),
            # CitationAgent
            _json_response(
                {
                    "citations": [
                        {"id": "c1", "source": "local", "url": "", "citation_text": "[1]"}
                    ],
                    "document_with_citations": "# AI Research Report [1]",
                }
            ),
        ],
    )


@pytest.fixture()
def mock_provider() -> MockLLMProvider:
    return _make_mock_provider()


@pytest.fixture()
def event_bus() -> WorkflowEventBus:
    bus = WorkflowEventBus()
    return bus


@pytest.fixture()
def factory(mock_provider, event_bus) -> ExecutionContextFactory:
    config = WorkflowConfig(
        workflow_timeout_seconds=30.0,
        node_timeout_seconds=10.0,
        verification_confidence_threshold=0.6,
        critic_score_threshold=0.7,
        retrieval_confidence_threshold=0.5,
        quality_gate_max_attempts=3,
    )
    return ExecutionContextFactory(
        provider=mock_provider,
        event_bus=event_bus,
        metrics_collector=WorkflowMetricsCollector(),
        checkpoint_store=InMemoryCheckpointer(),
        default_config=config,
    )


@pytest.fixture()
def engine(factory) -> WorkflowEngine:
    return WorkflowEngine(factory=factory)


# ── Happy-path test ───────────────────────────────────────────────────────────


class TestWorkflowEngineHappyPath:
    async def test_run_completes_successfully(self, engine):
        result = await engine.run(user_request="Analyze AI platforms")
        assert result.status == WorkflowStatus.COMPLETED
        assert result.workflow_id
        assert result.task_id
        assert result.final_report is not None

    async def test_result_contains_timeline(self, engine):
        result = await engine.run(user_request="Analyze AI platforms")
        assert "events" in result.timeline
        assert result.timeline["total_elapsed_ms"] >= 0

    async def test_result_contains_metrics(self, engine):
        result = await engine.run(user_request="Analyze AI platforms")
        assert "workflow_id" in result.metrics
        assert "node_metrics" in result.metrics

    async def test_events_emitted(self, engine, event_bus):
        received = []

        async def collect(event):
            received.append(event.event_type)

        event_bus.subscribe_all(collect)

        await engine.run(user_request="Analyze AI platforms")
        assert WorkflowEventType.WORKFLOW_STARTED in received
        assert WorkflowEventType.WORKFLOW_COMPLETED in received

    async def test_checkpoint_saved_on_completion(self, factory):
        engine = WorkflowEngine(factory=factory)
        result = await engine.run(user_request="Test request")
        assert result.checkpoint_id is not None

    async def test_custom_task_and_workflow_ids(self, engine):
        result = await engine.run(
            user_request="Test",
            task_id="my-task-123",
            workflow_id="my-wf-456",
        )
        assert result.task_id == "my-task-123"
        assert result.workflow_id == "my-wf-456"


# ── Timeout test ──────────────────────────────────────────────────────────────


class TestWorkflowEngineTimeout:
    async def test_timeout_raises_error(self, factory):
        # Set an impossibly short timeout
        config = WorkflowConfig(workflow_timeout_seconds=0.001)
        factory._default_config = config

        # Slow mock
        async def slow_generate(*args, **kwargs):
            await asyncio.sleep(1.0)
            from app.agents.providers import LLMResponse

            return LLMResponse(content="{}", prompt_tokens=0, completion_tokens=0)

        factory._provider.generate = slow_generate
        engine = WorkflowEngine(factory=factory)

        with pytest.raises(WorkflowTimeoutError):
            await engine.run(user_request="slow query")


# ── Cancellation test ─────────────────────────────────────────────────────────


class TestWorkflowEngineCancellation:
    async def test_cancel_running_workflow(self, factory):
        engine = WorkflowEngine(factory=factory)

        async def slow_generate(*args, **kwargs):
            await asyncio.sleep(5.0)
            from app.agents.providers import LLMResponse

            return LLMResponse(content="{}", prompt_tokens=0, completion_tokens=0)

        factory._provider.generate = slow_generate

        wf_id = "wf-cancel-test"
        run_task = asyncio.create_task(engine.run(user_request="slow", workflow_id=wf_id))
        await asyncio.sleep(0.05)
        await engine.cancel(wf_id)

        with pytest.raises((WorkflowCancelled, asyncio.CancelledError)):
            await run_task


# ── Error handling tests ──────────────────────────────────────────────────────


class TestWorkflowEngineErrors:
    async def test_invalid_json_from_agent_raises(self, factory):
        """Node fails when agent returns non-JSON — engine propagates."""
        bad_provider = MockLLMProvider(default_response="not-json")
        factory._provider = bad_provider
        engine = WorkflowEngine(factory=factory)
        with pytest.raises(NodeExecutionError):
            await engine.run(user_request="will fail")


# ── Human approval tests ──────────────────────────────────────────────────────


class TestWorkflowHumanApproval:
    async def test_pauses_when_approval_required(self, mock_provider, event_bus):
        config = WorkflowConfig(
            human_approval_enabled=True,
            verification_confidence_threshold=0.0,  # verification always passes
        )
        store = InMemoryCheckpointer()
        factory = ExecutionContextFactory(
            provider=mock_provider,
            event_bus=event_bus,
            checkpoint_store=store,
            default_config=config,
        )
        engine = WorkflowEngine(factory=factory)

        # Patch HumanApprovalNode to always raise HumanApprovalRequired
        with patch(
            "app.orchestration.nodes.HumanApprovalNode",
            side_effect=HumanApprovalRequired("t1", "human_approval", {}),
        ):
            result = await engine.run(user_request="needs approval")

        assert result.status == WorkflowStatus.PAUSED
        assert result.checkpoint_id is not None


# ── Graph compilation test ────────────────────────────────────────────────────


class TestGraphCompilation:
    async def test_graph_compiles_sequential(self, factory):
        from app.orchestration.graph import compile_research_graph

        ctx = factory.create(task_id="t1", workflow_id="wf1")
        graph = compile_research_graph(ctx)
        assert graph is not None

    async def test_graph_compiles_parallel(self, factory):
        from app.orchestration.graph import compile_research_graph

        config = WorkflowConfig(parallel_research_enabled=True)
        ctx = factory.create(task_id="t1", workflow_id="wf1", config_override=config)
        graph = compile_research_graph(ctx)
        assert graph is not None
