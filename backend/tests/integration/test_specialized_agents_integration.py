"""Integration tests verifying specialized agent workflows and pipeline execution."""

from __future__ import annotations

import json

import pytest

from app.agents import (
    AgentContext,
    AgentState,
    PromptRegistry,
    ToolExecutor,
    ToolRegistry,
    metrics_collector,
)
from app.agents.providers import MockLLMProvider
from app.agents.specialized import (
    PlannerAgent,
    ResearchAgent,
    VerificationAgent,
    WriterAgent,
)


@pytest.mark.asyncio
async def test_specialized_agents_pipeline_integration() -> None:
    """Simulates a sequential pipeline run using multiple specialized agents."""
    metrics_collector.clear()

    prompt_registry = PromptRegistry()
    tool_registry = ToolRegistry()
    tool_executor = ToolExecutor(tool_registry)

    # 1. Setup Mock Provider responses for each step of the pipeline
    planner_resp = {
        "tasks": [
            {
                "id": "t1",
                "description": "Collect source material",
                "priority": "high",
                "dependencies": [],
            }
        ],
        "dependency_graph": {"t1": []},
        "priorities": ["t1"],
    }
    researcher_resp = {
        "reasoning": "We gathered source material.",
        "findings": [
            {
                "claim": "AI models need alignment",
                "evidence": "Ouyang et al. (2022)",
                "confidence": "high",
            }
        ],
        "structured_research": {
            "title": "Alignment Research",
            "sections": [{"heading": "Findings", "content": "Evidence supports alignment."}],
        },
    }
    verifier_resp = {
        "conflicts": [],
        "confidence_score": 0.95,
        "cross_validated_evidence": [
            {
                "claim": "AI models need alignment",
                "verified": True,
                "sources": ["Ouyang 2022"],
            }
        ],
    }
    writer_resp = {
        "markdown": "# Report on Alignment",
        "json": {"title": "Alignment Report", "summary": "Aligned AI models", "sections": []},
        "html": "<h1>Report on Alignment</h1>",
    }

    # Queue mock responses in order of agent execution
    provider = MockLLMProvider(
        responses=[
            json.dumps(planner_resp),
            json.dumps(researcher_resp),
            json.dumps(verifier_resp),
            json.dumps(writer_resp),
        ]
    )

    # 2. Instantiate agents
    planner = PlannerAgent(
        metadata=PlannerAgent.DEFAULT_METADATA,
        capabilities=PlannerAgent.DEFAULT_CAPABILITIES,
        config=PlannerAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )
    researcher = ResearchAgent(
        metadata=ResearchAgent.DEFAULT_METADATA,
        capabilities=ResearchAgent.DEFAULT_CAPABILITIES,
        config=ResearchAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )
    verifier = VerificationAgent(
        metadata=VerificationAgent.DEFAULT_METADATA,
        capabilities=VerificationAgent.DEFAULT_CAPABILITIES,
        config=VerificationAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )
    writer = WriterAgent(
        metadata=WriterAgent.DEFAULT_METADATA,
        capabilities=WriterAgent.DEFAULT_CAPABILITIES,
        config=WriterAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )

    context = AgentContext(task_id="pipeline-task-1")

    # Step 1: Run Planner
    state = AgentState(data={"goal": "Plan alignment research"})
    planner_result = await planner.run(state, context)
    assert planner_result.status == "SUCCESS"
    assert len(planner_result.data["tasks"]) == 1

    # Step 2: Run Researcher
    state = AgentState(data={"query": "Research alignment methodologies"})
    researcher_result = await researcher.run(state, context)
    assert researcher_result.status == "SUCCESS"
    assert researcher_result.data["findings"][0]["claim"] == "AI models need alignment"

    # Step 3: Run Verifier
    state = AgentState(data={"evidence": researcher_result.data["findings"]})
    verifier_result = await verifier.run(state, context)
    assert verifier_result.status == "SUCCESS"
    assert verifier_result.data["confidence_score"] == 0.95

    # Step 4: Run Writer
    state = AgentState(data={"content": verifier_result.data["cross_validated_evidence"]})
    writer_result = await writer.run(state, context)
    assert writer_result.status == "SUCCESS"
    assert "markdown" in writer_result.data

    # Verify metrics collector
    p_metrics = metrics_collector.get_metrics_for_agent("planner")
    r_metrics = metrics_collector.get_metrics_for_agent("researcher")
    v_metrics = metrics_collector.get_metrics_for_agent("verifier")
    w_metrics = metrics_collector.get_metrics_for_agent("writer")

    assert p_metrics.call_count == 1
    assert r_metrics.call_count == 1
    assert v_metrics.call_count == 1
    assert w_metrics.call_count == 1
