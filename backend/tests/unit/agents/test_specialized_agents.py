"""Unit tests for specialized agent implementations."""

from __future__ import annotations

import json

import pytest

from app.agents import (
    AgentContext,
    AgentState,
    PromptRegistry,
    ToolExecutor,
    ToolRegistry,
)
from app.agents.providers import MockLLMProvider
from app.agents.specialized import (
    CitationAgent,
    CriticAgent,
    PlannerAgent,
    ResearchAgent,
    RetrievalAgent,
    VerificationAgent,
    WebSearchAgent,
    WriterAgent,
)


@pytest.fixture
def agent_deps() -> tuple[PromptRegistry, ToolExecutor]:
    prompt_registry = PromptRegistry()
    tool_registry = ToolRegistry()
    tool_executor = ToolExecutor(tool_registry)
    return prompt_registry, tool_executor


@pytest.mark.asyncio
async def test_planner_agent(agent_deps: tuple[PromptRegistry, ToolExecutor]) -> None:
    prompt_registry, tool_executor = agent_deps

    mock_response = {
        "tasks": [
            {"id": "t1", "description": "Gather raw data", "priority": "high", "dependencies": []},
            {
                "id": "t2",
                "description": "Synthesize data",
                "priority": "medium",
                "dependencies": ["t1"],
            },
        ],
        "dependency_graph": {"t1": [], "t2": ["t1"]},
        "priorities": ["t1", "t2"],
    }
    provider = MockLLMProvider(responses=[json.dumps(mock_response)])

    agent = PlannerAgent(
        metadata=PlannerAgent.DEFAULT_METADATA,
        capabilities=PlannerAgent.DEFAULT_CAPABILITIES,
        config=PlannerAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )

    state = AgentState(
        data={"goal": "Research the impact of quantum computing on modern cryptography"}
    )
    context = AgentContext()

    result = await agent.run(state, context)
    print("RESULT ERROR:", result.error)
    assert result.status == "SUCCESS"
    assert "tasks" in result.data
    assert "dependency_graph" in result.data
    assert "priorities" in result.data
    assert result.data["priorities"] == ["t1", "t2"]

    # Test error when missing goal
    failed_result = await agent.run(AgentState(data={}), context)
    assert failed_result.status == "FAILED"
    assert "requires 'goal'" in failed_result.error


@pytest.mark.asyncio
async def test_research_agent(agent_deps: tuple[PromptRegistry, ToolExecutor]) -> None:
    prompt_registry, tool_executor = agent_deps

    mock_response = {
        "reasoning": "We need to analyze quantum algorithms.",
        "findings": [
            {
                "claim": "Shor's algorithm breaks RSA",
                "evidence": "Shor (1994)",
                "confidence": "high",
            }
        ],
        "structured_research": {
            "title": "Quantum Threat Model",
            "sections": [{"heading": "Introduction", "content": "Overview of threats"}],
        },
    }
    provider = MockLLMProvider(responses=[json.dumps(mock_response)])

    agent = ResearchAgent(
        metadata=ResearchAgent.DEFAULT_METADATA,
        capabilities=ResearchAgent.DEFAULT_CAPABILITIES,
        config=ResearchAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )

    state = AgentState(data={"query": "Quantum cryptography threats"})
    context = AgentContext()

    result = await agent.run(state, context)
    assert result.status == "SUCCESS"
    assert "reasoning" in result.data
    assert "findings" in result.data
    assert result.data["findings"][0]["claim"] == "Shor's algorithm breaks RSA"


@pytest.mark.asyncio
async def test_retrieval_agent(agent_deps: tuple[PromptRegistry, ToolExecutor]) -> None:
    prompt_registry, tool_executor = agent_deps

    mock_response = {
        "results": [
            {
                "title": "Doc A",
                "content": "Retrieval metrics details",
                "score": 0.95,
                "source": "vector",
            }
        ],
        "query": "Retrieval agent info",
    }
    provider = MockLLMProvider(responses=[json.dumps(mock_response)])

    agent = RetrievalAgent(
        metadata=RetrievalAgent.DEFAULT_METADATA,
        capabilities=RetrievalAgent.DEFAULT_CAPABILITIES,
        config=RetrievalAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )

    state = AgentState(data={"query": "Retrieval agent info"})
    context = AgentContext()

    result = await agent.run(state, context)
    assert result.status == "SUCCESS"
    assert "results" in result.data
    assert len(result.data["results"]) == 1
    assert result.data["results"][0]["title"] == "Doc A"


@pytest.mark.asyncio
async def test_web_search_agent(agent_deps: tuple[PromptRegistry, ToolExecutor]) -> None:
    prompt_registry, tool_executor = agent_deps

    mock_response = {
        "results": [{"title": "Search A", "url": "https://example.com/a", "snippet": "Snippet A"}],
        "query": "Web search details",
    }
    provider = MockLLMProvider(responses=[json.dumps(mock_response)])

    agent = WebSearchAgent(
        metadata=WebSearchAgent.DEFAULT_METADATA,
        capabilities=WebSearchAgent.DEFAULT_CAPABILITIES,
        config=WebSearchAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )

    state = AgentState(data={"query": "Web search details"})
    context = AgentContext()

    result = await agent.run(state, context)
    assert result.status == "SUCCESS"
    assert "results" in result.data
    assert result.data["results"][0]["url"] == "https://example.com/a"


@pytest.mark.asyncio
async def test_verification_agent(agent_deps: tuple[PromptRegistry, ToolExecutor]) -> None:
    prompt_registry, tool_executor = agent_deps

    mock_response = {
        "conflicts": [
            {
                "claim_a": "RSA is secure",
                "claim_b": "RSA is broken",
                "description": "Contradictory state",
            }
        ],
        "confidence_score": 0.45,
        "cross_validated_evidence": [
            {
                "claim": "Quantum computers can execute Shor's algorithm",
                "verified": True,
                "sources": ["Shor 1994"],
            }
        ],
    }
    provider = MockLLMProvider(responses=[json.dumps(mock_response)])

    agent = VerificationAgent(
        metadata=VerificationAgent.DEFAULT_METADATA,
        capabilities=VerificationAgent.DEFAULT_CAPABILITIES,
        config=VerificationAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )

    state = AgentState(data={"evidence": "Conflicting evidence on cryptosystem status"})
    context = AgentContext()

    result = await agent.run(state, context)
    assert result.status == "SUCCESS"
    assert "conflicts" in result.data
    assert result.data["confidence_score"] == 0.45


@pytest.mark.asyncio
async def test_critic_agent(agent_deps: tuple[PromptRegistry, ToolExecutor]) -> None:
    prompt_registry, tool_executor = agent_deps

    mock_response = {
        "hallucinations": [
            {
                "statement": "Quantum computers are widely deployed in cellphones",
                "reason": "No evidence",
            }
        ],
        "factual_score": 0.72,
        "improvement_recommendations": ["Clarify deployment timeline"],
    }
    provider = MockLLMProvider(responses=[json.dumps(mock_response)])

    agent = CriticAgent(
        metadata=CriticAgent.DEFAULT_METADATA,
        capabilities=CriticAgent.DEFAULT_CAPABILITIES,
        config=CriticAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )

    state = AgentState(
        data={"response": "Quantum phone draft", "references": "Quantum Computing Basics"}
    )
    context = AgentContext()

    result = await agent.run(state, context)
    assert result.status == "SUCCESS"
    assert len(result.data["hallucinations"]) == 1
    assert result.data["factual_score"] == 0.72


@pytest.mark.asyncio
async def test_writer_agent(agent_deps: tuple[PromptRegistry, ToolExecutor]) -> None:
    prompt_registry, tool_executor = agent_deps

    mock_response = {
        "markdown": "# Quantum Report\n\nQuantum algorithms are fast.",
        "json": {
            "title": "Quantum Report",
            "summary": "Report on speed",
            "sections": [{"heading": "Speed", "paragraphs": ["Algorithms run fast."]}],
        },
        "html": "<h1>Quantum Report</h1><p>Algorithms run fast.</p>",
    }
    provider = MockLLMProvider(responses=[json.dumps(mock_response)])

    agent = WriterAgent(
        metadata=WriterAgent.DEFAULT_METADATA,
        capabilities=WriterAgent.DEFAULT_CAPABILITIES,
        config=WriterAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )

    state = AgentState(data={"content": "Report data"})
    context = AgentContext()

    result = await agent.run(state, context)
    assert result.status == "SUCCESS"
    assert "markdown" in result.data
    assert "json" in result.data
    assert "html" in result.data


@pytest.mark.asyncio
async def test_citation_agent(agent_deps: tuple[PromptRegistry, ToolExecutor]) -> None:
    prompt_registry, tool_executor = agent_deps

    mock_response = {
        "citations": [
            {
                "id": "cit_1",
                "source": "Shor 1994",
                "url": "https://shor.org",
                "citation_text": "[1] Shor, 1994",
            }
        ],
        "document_with_citations": "Quantum computing is fast [1].",
    }
    provider = MockLLMProvider(responses=[json.dumps(mock_response)])

    agent = CitationAgent(
        metadata=CitationAgent.DEFAULT_METADATA,
        capabilities=CitationAgent.DEFAULT_CAPABILITIES,
        config=CitationAgent.DEFAULT_CONFIG,
        provider=provider,
        prompt_registry=prompt_registry,
        tool_executor=tool_executor,
    )

    state = AgentState(data={"document": "Quantum computing is fast.", "sources": "Shor 1994"})
    context = AgentContext()

    result = await agent.run(state, context)
    assert result.status == "SUCCESS"
    assert "citations" in result.data
    assert result.data["document_with_citations"] == "Quantum computing is fast [1]."
