"""Workflow node implementations — each node wraps a specialized agent.

Every node:
1. Builds the AgentState from the workflow state.
2. Runs the agent with the execution context.
3. Returns a partial state dict that LangGraph merges via reducers.
4. Records timeline events and metrics.
5. Handles retries, timeouts, and errors consistently.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from app.agents.base import AgentContext, AgentState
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
from app.config.logging import get_logger
from app.orchestration.errors import HumanApprovalRequired, NodeExecutionError

if TYPE_CHECKING:
    from app.orchestration.context import ExecutionContext
    from app.orchestration.state import ResearchWorkflowState

log = get_logger(__name__)


def _agent_context(exec_ctx: ExecutionContext) -> AgentContext:
    return AgentContext(task_id=exec_ctx.task_id, session_id=exec_ctx.workflow_id)


async def _run_node(
    node_name: str,
    exec_ctx: ExecutionContext,
    agent_state_data: dict[str, Any],
    agent_cls: type,
    agent_kwargs: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], int, int, int]:
    """Run an agent node and return (result_data, prompt_tokens, completion_tokens, duration_ms)."""
    agent_cfg = exec_ctx.build_agent_config()
    agent_cls_defaults = getattr(agent_cls, "DEFAULT_METADATA", None)
    agent_caps = getattr(agent_cls, "DEFAULT_CAPABILITIES", None)

    from app.agents.base import AgentCapabilities, AgentMetadata

    metadata = agent_cls_defaults or AgentMetadata(name=node_name, description=node_name)
    capabilities = agent_caps or AgentCapabilities()

    kwargs: dict[str, Any] = {
        "metadata": metadata,
        "capabilities": capabilities,
        "config": agent_cfg,
        "provider": exec_ctx.provider,
        "prompt_registry": exec_ctx.prompt_registry,
        "tool_executor": exec_ctx.tool_executor,
        **(agent_kwargs or {}),
    }
    agent = agent_cls(**kwargs)

    agent_state = AgentState(data=agent_state_data)
    ctx = _agent_context(exec_ctx)

    from app.orchestration.events import WorkflowEvent, WorkflowEventType

    await exec_ctx.event_bus.publish(
        WorkflowEvent(
            event_type=WorkflowEventType.NODE_STARTED,
            workflow_id=exec_ctx.workflow_id,
            task_id=exec_ctx.task_id,
            node_name=node_name,
            payload={"input": agent_state_data},
        )
    )

    try:
        start = time.monotonic()
        result = await agent.run(agent_state, ctx)
        duration_ms = int((time.monotonic() - start) * 1000)

        if result.status == "FAILED":
            raise NodeExecutionError(node_name, Exception(result.error or "Unknown agent error"))

        await exec_ctx.event_bus.publish(
            WorkflowEvent(
                event_type=WorkflowEventType.NODE_COMPLETED,
                workflow_id=exec_ctx.workflow_id,
                task_id=exec_ctx.task_id,
                node_name=node_name,
                payload={
                    "duration_ms": duration_ms,
                    "prompt_tokens": result.prompt_tokens,
                    "completion_tokens": result.completion_tokens,
                },
            )
        )
        return result.data, result.prompt_tokens, result.completion_tokens, duration_ms
    except Exception as e:
        await exec_ctx.event_bus.publish(
            WorkflowEvent(
                event_type=WorkflowEventType.NODE_FAILED,
                workflow_id=exec_ctx.workflow_id,
                task_id=exec_ctx.task_id,
                node_name=node_name,
                payload={"error": str(e)},
            )
        )
        raise


# ── Individual node functions ─────────────────────────────────────────────────


async def PlannerNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Decompose the user request into a prioritized task graph."""
    node_name = "planner"
    exec_ctx.timeline.record_node_start(node_name)
    state.mark_node_running(node_name)

    try:
        data, pt, ct, dur = await _run_node(
            node_name,
            exec_ctx,
            {"goal": state.user_request},
            PlannerAgent,
        )
        exec_ctx.timeline.record_node_complete(node_name)
        exec_ctx.metrics.record_node_execution(node_name, dur, True, pt, ct)
        state.mark_node_completed(node_name)
        return {
            "plan": data,
            "tasks": data.get("tasks", []),
            "dependency_graph": data.get("dependency_graph", {}),
            "priorities": data.get("priorities", []),
            "total_prompt_tokens": pt,
            "total_completion_tokens": ct,
            "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
            "completed_nodes": [*state.completed_nodes, node_name],
        }
    except Exception as e:
        exec_ctx.timeline.record_node_failed(node_name, str(e))
        exec_ctx.metrics.record_node_execution(node_name, 0, False)
        state.mark_node_failed(node_name)
        raise


async def ResearchNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Execute ReAct research loop, collecting findings."""
    node_name = "research"
    exec_ctx.timeline.record_node_start(node_name)
    state.mark_node_running(node_name)
    retry_count = state.increment_retry(node_name)

    try:
        query = state.user_request
        if state.tasks:
            first = state.tasks[0]
            query = first.get("description", query)

        data, pt, ct, dur = await _run_node(
            node_name,
            exec_ctx,
            {"query": query, "tools_schema": None},
            ResearchAgent,
        )
        exec_ctx.timeline.record_node_complete(node_name)
        exec_ctx.metrics.record_node_execution(node_name, dur, True, pt, ct, retry_count > 1)
        state.mark_node_completed(node_name)
        return {
            "research_findings": state.research_findings + data.get("findings", []),
            "structured_research": data.get("structured_research", {}),
            "research_reasoning": data.get("reasoning", ""),
            "total_prompt_tokens": pt,
            "total_completion_tokens": ct,
            "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
            "completed_nodes": [*state.completed_nodes, node_name],
            "retry_counts": state.retry_counts,
        }
    except Exception as e:
        exec_ctx.timeline.record_node_failed(node_name, str(e))
        exec_ctx.metrics.record_node_execution(node_name, 0, False)
        state.mark_node_failed(node_name)
        raise


async def RetrievalNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Retrieve relevant knowledge from vector/hybrid search."""
    node_name = "retrieval"
    exec_ctx.timeline.record_node_start(node_name)
    state.mark_node_running(node_name)

    try:
        data, pt, ct, dur = await _run_node(
            node_name,
            exec_ctx,
            {"query": state.user_request},
            RetrievalAgent,
        )
        results = data.get("results", [])
        # Compute average retrieval score as confidence
        scores = [r.get("score", 0.0) for r in results if isinstance(r.get("score"), float)]
        confidence = sum(scores) / len(scores) if scores else 0.3

        exec_ctx.timeline.record_node_complete(node_name)
        exec_ctx.metrics.record_node_execution(node_name, dur, True, pt, ct)
        state.mark_node_completed(node_name)
        return {
            "retrieved_documents": state.retrieved_documents + results,
            "retrieval_confidence": confidence,
            "retrieval_query": data.get("query", state.user_request),
            "total_prompt_tokens": pt,
            "total_completion_tokens": ct,
            "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
            "completed_nodes": [*state.completed_nodes, node_name],
        }
    except Exception as e:
        exec_ctx.timeline.record_node_failed(node_name, str(e))
        exec_ctx.metrics.record_node_execution(node_name, 0, False)
        state.mark_node_failed(node_name)
        raise


async def WebSearchNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Execute web search, setting web_search_failed on error."""
    node_name = "web_search"
    exec_ctx.timeline.record_node_start(node_name)
    state.mark_node_running(node_name)
    retry_count = state.increment_retry(node_name)

    try:
        data, pt, ct, dur = await _run_node(
            node_name,
            exec_ctx,
            {"query": state.user_request},
            WebSearchAgent,
        )
        exec_ctx.timeline.record_node_complete(node_name)
        exec_ctx.metrics.record_node_execution(node_name, dur, True, pt, ct, retry_count > 1)
        state.mark_node_completed(node_name)
        return {
            "web_search_results": state.web_search_results + data.get("results", []),
            "web_search_failed": False,
            "total_prompt_tokens": pt,
            "total_completion_tokens": ct,
            "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
            "completed_nodes": [*state.completed_nodes, node_name],
            "retry_counts": state.retry_counts,
        }
    except Exception as e:
        log.warning("web_search.failed", error=str(e))
        exec_ctx.timeline.record_node_failed(node_name, str(e))
        exec_ctx.metrics.record_node_execution(node_name, 0, False)
        state.mark_node_failed(node_name)
        # Graceful failure — set flag and continue
        return {
            "web_search_failed": True,
            "node_statuses": {**state.node_statuses, node_name: "FAILED"},
            "failed_nodes": [*state.failed_nodes, node_name],
            "retry_counts": state.retry_counts,
        }


async def VerificationNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Cross-validate evidence and compute confidence score."""
    node_name = "verification"
    exec_ctx.timeline.record_node_start(node_name)
    state.mark_node_running(node_name)

    evidence = state.all_evidence()
    threshold = exec_ctx.config.verification_confidence_threshold

    try:
        data, pt, ct, dur = await _run_node(
            node_name,
            exec_ctx,
            {"evidence": evidence},
            VerificationAgent,
        )
        confidence = float(data.get("confidence_score", 0.0))
        passed = confidence >= threshold

        exec_ctx.timeline.record_node_complete(
            node_name, {"confidence": confidence, "passed": passed}
        )
        exec_ctx.metrics.record_node_execution(node_name, dur, True, pt, ct)
        state.mark_node_completed(node_name)
        return {
            "verification_passed": passed,
            "confidence_score": confidence,
            "conflicts": state.conflicts + data.get("conflicts", []),
            "cross_validated_evidence": data.get("cross_validated_evidence", []),
            "total_prompt_tokens": pt,
            "total_completion_tokens": ct,
            "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
            "completed_nodes": [*state.completed_nodes, node_name],
        }
    except Exception as e:
        exec_ctx.timeline.record_node_failed(node_name, str(e))
        exec_ctx.metrics.record_node_execution(node_name, 0, False)
        state.mark_node_failed(node_name)
        raise


async def CriticNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Evaluate factual quality and produce a critic score."""
    node_name = "critic"
    exec_ctx.timeline.record_node_start(node_name)
    state.mark_node_running(node_name)

    response_text = state.report_markdown or str(state.structured_research)
    references = [e.get("source", "") for e in state.cross_validated_evidence]

    try:
        data, pt, ct, dur = await _run_node(
            node_name,
            exec_ctx,
            {"response": response_text, "references": references},
            CriticAgent,
        )
        exec_ctx.timeline.record_node_complete(node_name)
        exec_ctx.metrics.record_node_execution(node_name, dur, True, pt, ct)
        state.mark_node_completed(node_name)
        return {
            "critic_score": float(data.get("factual_score", 0.0)),
            "hallucinations": state.hallucinations + data.get("hallucinations", []),
            "improvement_recommendations": data.get("improvement_recommendations", []),
            "total_prompt_tokens": pt,
            "total_completion_tokens": ct,
            "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
            "completed_nodes": [*state.completed_nodes, node_name],
        }
    except Exception as e:
        exec_ctx.timeline.record_node_failed(node_name, str(e))
        exec_ctx.metrics.record_node_execution(node_name, 0, False)
        state.mark_node_failed(node_name)
        raise


async def WriterNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Compile research into a structured report."""
    node_name = "writer"
    exec_ctx.timeline.record_node_start(node_name)
    state.mark_node_running(node_name)
    retry_count = state.increment_retry(node_name)

    content = {
        "research": state.structured_research,
        "findings": state.research_findings,
        "evidence": state.cross_validated_evidence,
        "recommendations": state.improvement_recommendations,
    }

    try:
        data, pt, ct, dur = await _run_node(
            node_name,
            exec_ctx,
            {"content": content},
            WriterAgent,
        )
        exec_ctx.timeline.record_node_complete(node_name)
        exec_ctx.metrics.record_node_execution(node_name, dur, True, pt, ct, retry_count > 1)
        state.mark_node_completed(node_name)
        return {
            "draft_report": data.get("json", {}),
            "report_markdown": data.get("markdown", ""),
            "report_html": data.get("html", ""),
            "total_prompt_tokens": pt,
            "total_completion_tokens": ct,
            "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
            "completed_nodes": [*state.completed_nodes, node_name],
            "retry_counts": state.retry_counts,
        }
    except Exception as e:
        exec_ctx.timeline.record_node_failed(node_name, str(e))
        exec_ctx.metrics.record_node_execution(node_name, 0, False)
        state.mark_node_failed(node_name)
        raise


async def CitationNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Format citations and embed them into the document."""
    node_name = "citation"
    exec_ctx.timeline.record_node_start(node_name)
    state.mark_node_running(node_name)

    sources = [r.get("source", r.get("url", "")) for r in state.retrieved_documents] + [
        r.get("url", "") for r in state.web_search_results
    ]

    try:
        data, pt, ct, dur = await _run_node(
            node_name,
            exec_ctx,
            {"document": state.report_markdown, "sources": sources},
            CitationAgent,
        )
        exec_ctx.timeline.record_node_complete(node_name)
        exec_ctx.metrics.record_node_execution(node_name, dur, True, pt, ct)
        state.mark_node_completed(node_name)

        final_report = {
            "summary": state.draft_report.get("summary", ""),
            "sections": state.draft_report.get("sections", []),
            "citations": data.get("citations", []),
            "document": data.get("document_with_citations", state.report_markdown),
            "markdown": state.report_markdown,
            "html": state.report_html,
            "metadata": {
                "total_tokens": (
                    state.total_prompt_tokens + state.total_completion_tokens + pt + ct
                ),
                "confidence_score": state.confidence_score,
                "critic_score": state.critic_score,
                "node_count": len(state.completed_nodes),
            },
        }
        return {
            "citations": state.citations + data.get("citations", []),
            "document_with_citations": data.get("document_with_citations", ""),
            "final_report": final_report,
            "status": "COMPLETED",
            "total_prompt_tokens": pt,
            "total_completion_tokens": ct,
            "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
            "completed_nodes": [*state.completed_nodes, node_name],
        }
    except Exception as e:
        exec_ctx.timeline.record_node_failed(node_name, str(e))
        exec_ctx.metrics.record_node_execution(node_name, 0, False)
        state.mark_node_failed(node_name)
        raise


async def HumanApprovalNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Pause the workflow for human review/approval.

    If ``human_approved`` is already True on entry (resume path), continue.
    Otherwise, raise HumanApprovalRequired to signal the engine to pause.
    """
    node_name = "human_approval"

    if state.human_approved:
        exec_ctx.timeline.record_human_approval(node_name, approved=True)
        log.info("human_approval.granted", workflow_id=exec_ctx.workflow_id)
        return {
            "human_approval_pending": False,
            "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
            "completed_nodes": [*state.completed_nodes, node_name],
        }

    # Signal engine to pause
    approval_context = {
        "confidence_score": state.confidence_score,
        "critic_score": state.critic_score,
        "verification_passed": state.verification_passed,
        "report_preview": state.report_markdown[:500] if state.report_markdown else "",
    }
    exec_ctx.timeline.record_human_approval(node_name, approved=False)
    raise HumanApprovalRequired(
        task_id=exec_ctx.task_id,
        node_name=node_name,
        context=approval_context,
    )


async def QualityGateNode(
    state: ResearchWorkflowState,
    exec_ctx: ExecutionContext,
) -> dict[str, Any]:
    """Evaluate overall quality before finalizing the report.

    Combines verification confidence and critic score into a gate decision.
    Does NOT loop — it raises QualityGateFailure if quality is insufficient
    after ``max_attempts`` tries (tracked in state.quality_gate_attempts).
    """
    from app.orchestration.errors import QualityGateFailure

    node_name = "quality_gate"
    gate_name = "final_quality"
    exec_ctx.timeline.record_node_start(node_name)

    threshold = exec_ctx.config.critic_score_threshold
    max_attempts = exec_ctx.config.quality_gate_max_attempts
    attempt = state.increment_quality_gate(gate_name)

    combined_score = (state.confidence_score + state.critic_score) / 2.0
    passed = combined_score >= threshold

    exec_ctx.timeline.record_quality_gate(gate_name, combined_score, threshold, passed)
    exec_ctx.metrics.record_quality_gate(gate_name, combined_score, threshold, passed)

    if not passed and attempt >= max_attempts:
        raise QualityGateFailure(gate_name, combined_score, threshold, attempt)

    exec_ctx.timeline.record_node_complete(node_name)
    return {
        "quality_gate_attempts": state.quality_gate_attempts,
        "node_statuses": {**state.node_statuses, node_name: "COMPLETED"},
        "completed_nodes": [*state.completed_nodes, node_name],
    }
