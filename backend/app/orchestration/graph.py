"""LangGraph graph builder and compiler for the research workflow.

ResearchGraphBuilder constructs the StateGraph step by step:
  1. Registers all node functions.
  2. Sets the entry point.
  3. Adds sequential edges for the default path.
  4. Adds conditional edges for routing decisions.
  5. Optionally adds parallel fan-out/fan-in for retrieval + web search.

compile_research_graph() is the public factory used by WorkflowEngine.
"""

import functools
from typing import Any

from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.config.logging import get_logger
from app.orchestration.context import ExecutionContext
from app.orchestration.errors import GraphCompilationError
from app.orchestration.nodes import (
    CitationNode,
    CriticNode,
    HumanApprovalNode,
    PlannerNode,
    QualityGateNode,
    ResearchNode,
    RetrievalNode,
    VerificationNode,
    WebSearchNode,
    WriterNode,
)
from app.orchestration.routing import NodeName, ResearchWorkflowRouter
from app.orchestration.state import ResearchWorkflowState

log = get_logger(__name__)


def _bind_node(node_fn: Any, exec_ctx: ExecutionContext) -> Any:
    """Return a LangGraph-compatible async callable with exec_ctx bound."""

    @functools.wraps(node_fn)
    async def _wrapped(state: ResearchWorkflowState) -> dict[str, Any]:
        return await node_fn(state, exec_ctx)

    return _wrapped


class ResearchGraphBuilder:
    """Builds and compiles the LangGraph StateGraph for the research workflow.

    Usage::

        builder = ResearchGraphBuilder(exec_ctx)
        compiled = builder.build()

    The builder supports two modes:
    - **Sequential**: retrieval → web_search → verification (default, safe).
    - **Parallel fan-out**: retrieval + web_search run concurrently, then
      fan-in before verification. Enabled via config.parallel_research_enabled.
    """

    def __init__(self, exec_ctx: ExecutionContext) -> None:
        self._ctx = exec_ctx
        self._config = exec_ctx.config

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _n(self, node_fn: Any) -> Any:
        """Bind execution context to a node function."""
        return _bind_node(node_fn, self._ctx)

    def _router(self) -> ResearchWorkflowRouter:
        return ResearchWorkflowRouter(
            confidence_threshold=self._config.retrieval_confidence_threshold,
            critic_threshold=self._config.critic_score_threshold,
            verification_threshold=self._config.verification_confidence_threshold,
            max_research_retries=self._config.max_research_retries,
            max_writer_retries=self._config.max_writer_retries,
            approval_enabled=self._config.human_approval_enabled,
        )

    # ── Graph construction ────────────────────────────────────────────────────

    def _add_nodes(self, graph: StateGraph) -> None:
        """Register all node callables with the graph."""
        graph.add_node(NodeName.PLANNER, self._n(PlannerNode))
        graph.add_node(NodeName.RESEARCH, self._n(ResearchNode))
        graph.add_node(NodeName.RETRIEVAL, self._n(RetrievalNode))
        graph.add_node(NodeName.WEB_SEARCH, self._n(WebSearchNode))
        graph.add_node(NodeName.VERIFICATION, self._n(VerificationNode))
        graph.add_node(NodeName.CRITIC, self._n(CriticNode))
        graph.add_node(NodeName.WRITER, self._n(WriterNode))
        graph.add_node(NodeName.CITATION, self._n(CitationNode))
        graph.add_node(NodeName.QUALITY_GATE, self._n(QualityGateNode))
        if self._config.human_approval_enabled:
            graph.add_node(NodeName.HUMAN_APPROVAL, self._n(HumanApprovalNode))

    def _add_sequential_edges(self, graph: StateGraph, router: ResearchWorkflowRouter) -> None:
        """Add edges for the default sequential workflow path."""
        # Fixed edges (no conditional branching)
        graph.add_edge(NodeName.PLANNER, NodeName.RESEARCH)
        graph.add_edge(NodeName.RESEARCH, NodeName.RETRIEVAL)

        # Retrieval → [web_search | verification] (conditional)
        graph.add_conditional_edges(
            NodeName.RETRIEVAL,
            router.after_retrieval,
            ResearchWorkflowRouter.RETRIEVAL_ROUTES,
        )

        # web_search → verification (always, even on failure)
        graph.add_conditional_edges(
            NodeName.WEB_SEARCH,
            router.after_web_search,
            ResearchWorkflowRouter.WEB_SEARCH_ROUTES,
        )

        # verification → [research | writer | human_approval] (conditional)
        # Route map must match nodes actually registered in the graph
        verification_routes = (
            ResearchWorkflowRouter.VERIFICATION_ROUTES
            if self._config.human_approval_enabled
            else ResearchWorkflowRouter.VERIFICATION_ROUTES_NO_APPROVAL
        )
        graph.add_conditional_edges(
            NodeName.VERIFICATION,
            router.after_verification_with_approval
            if self._config.human_approval_enabled
            else router.after_verification,
            verification_routes,
        )

        # human_approval → writer (only if enabled)
        if self._config.human_approval_enabled:
            graph.add_edge(NodeName.HUMAN_APPROVAL, NodeName.WRITER)

        # writer → critic (always — critic evaluates each draft)
        graph.add_edge(NodeName.WRITER, NodeName.CRITIC)

        # critic → [writer_retry | citation] (conditional)
        graph.add_conditional_edges(
            NodeName.CRITIC,
            router.after_critic,
            ResearchWorkflowRouter.CRITIC_ROUTES,
        )

        # citation → quality_gate → END
        graph.add_edge(NodeName.CITATION, NodeName.QUALITY_GATE)
        graph.add_edge(NodeName.QUALITY_GATE, END)

    def _add_parallel_edges(self, graph: StateGraph, router: ResearchWorkflowRouter) -> None:
        """Fan-out retrieval + web_search in parallel, fan-in at verification."""
        graph.add_edge(NodeName.PLANNER, NodeName.RESEARCH)
        # After research, fan out to BOTH retrieval and web_search
        graph.add_edge(NodeName.RESEARCH, NodeName.RETRIEVAL)
        graph.add_edge(NodeName.RESEARCH, NodeName.WEB_SEARCH)
        # Both fan-in at verification
        graph.add_edge(NodeName.RETRIEVAL, NodeName.VERIFICATION)
        graph.add_edge(NodeName.WEB_SEARCH, NodeName.VERIFICATION)

        _vr = (
            ResearchWorkflowRouter.VERIFICATION_ROUTES
            if self._config.human_approval_enabled
            else ResearchWorkflowRouter.VERIFICATION_ROUTES_NO_APPROVAL
        )
        graph.add_conditional_edges(
            NodeName.VERIFICATION,
            router.after_verification_with_approval
            if self._config.human_approval_enabled
            else router.after_verification,
            _vr,
        )
        if self._config.human_approval_enabled:
            graph.add_edge(NodeName.HUMAN_APPROVAL, NodeName.WRITER)

        graph.add_edge(NodeName.WRITER, NodeName.CRITIC)
        graph.add_conditional_edges(
            NodeName.CRITIC,
            router.after_critic,
            ResearchWorkflowRouter.CRITIC_ROUTES,
        )
        graph.add_edge(NodeName.CITATION, NodeName.QUALITY_GATE)
        graph.add_edge(NodeName.QUALITY_GATE, END)

    # ── Public API ────────────────────────────────────────────────────────────

    def build(self) -> CompiledStateGraph:
        """Build and compile the LangGraph StateGraph.

        Returns the compiled graph ready to invoke.
        Raises GraphCompilationError on any compilation failure.
        """
        try:
            # LangGraph StateGraph uses the Pydantic model directly
            graph = StateGraph(ResearchWorkflowState)
            router = self._router()

            self._add_nodes(graph)
            graph.set_entry_point(NodeName.PLANNER)

            if self._config.parallel_research_enabled:
                log.info("graph.parallel_mode.enabled")
                self._add_parallel_edges(graph, router)
            else:
                self._add_sequential_edges(graph, router)

            compiled = graph.compile()
            log.info(
                "graph.compiled",
                parallel=self._config.parallel_research_enabled,
                human_approval=self._config.human_approval_enabled,
            )
            return compiled

        except GraphCompilationError:
            raise
        except Exception as e:
            raise GraphCompilationError(f"Failed to compile research workflow graph: {e}") from e


def compile_research_graph(exec_ctx: ExecutionContext) -> CompiledStateGraph:
    """Convenience factory — compile the default research workflow graph."""
    return ResearchGraphBuilder(exec_ctx).build()
