"""Conditional routing logic for the research workflow.

Implements all routing decisions as pure, testable functions so they can
be used both as LangGraph conditional edge callables and in unit tests
without spinning up the full graph.

Routing rules:
1. Post-verification: if verification failed → back to research (retry loop).
2. Post-critic:       if critic_score < threshold → back to writer (retry loop).
3. Post-retrieval:    if retrieval_confidence < threshold → invoke web search.
4. Post-web-search:   if web_search_failed → continue with internal knowledge.
5. Human approval:    if human_approval_pending → pause graph at approval node.
"""

from enum import StrEnum
from typing import Any, ClassVar

from pydantic import BaseModel, Field

from app.config.logging import get_logger
from app.orchestration.state import ResearchWorkflowState

log = get_logger(__name__)


class RoutingDecision(BaseModel):
    """The outcome of a routing evaluation."""

    next_node: str
    reason: str
    metadata: dict[str, Any] = Field(default_factory=dict)


# ── Node name constants ───────────────────────────────────────────────────────


class NodeName(StrEnum):
    """Canonical node names used throughout the graph."""

    PLANNER = "planner"
    RESEARCH = "research"
    RETRIEVAL = "retrieval"
    WEB_SEARCH = "web_search"
    VERIFICATION = "verification"
    CRITIC = "critic"
    WRITER = "writer"
    CITATION = "citation"
    HUMAN_APPROVAL = "human_approval"
    QUALITY_GATE = "quality_gate"
    END = "__end__"


# ── Pure routing functions ────────────────────────────────────────────────────


def route_after_retrieval(
    state: ResearchWorkflowState,
    confidence_threshold: float = 0.5,
    max_retries: int = 2,
) -> RoutingDecision:
    """Route after retrieval: go to web_search if confidence is low.

    Falls back to web_search only up to ``max_retries`` times to prevent
    an infinite loop between retrieval and web_search.
    """
    retry_count = state.get_retry_count(NodeName.WEB_SEARCH)

    if state.retrieval_confidence < confidence_threshold and retry_count < max_retries:
        return RoutingDecision(
            next_node=NodeName.WEB_SEARCH,
            reason=(
                f"Retrieval confidence {state.retrieval_confidence:.2f} "
                f"< threshold {confidence_threshold:.2f}. "
                f"Routing to web_search (attempt {retry_count + 1}/{max_retries})."
            ),
            metadata={"confidence": state.retrieval_confidence, "threshold": confidence_threshold},
        )

    return RoutingDecision(
        next_node=NodeName.VERIFICATION,
        reason=(
            f"Retrieval confidence {state.retrieval_confidence:.2f} "
            f">= threshold or max retries reached. Proceeding to verification."
        ),
    )


def route_after_web_search(
    state: ResearchWorkflowState,
) -> RoutingDecision:
    """Route after web search: continue to verification regardless of failure.

    If web search failed, the state flag is set and downstream nodes use
    internal knowledge.  This prevents the workflow from being blocked.
    """
    if state.web_search_failed:
        return RoutingDecision(
            next_node=NodeName.VERIFICATION,
            reason="Web search failed. Continuing with available internal knowledge.",
            metadata={"web_search_failed": True},
        )

    return RoutingDecision(
        next_node=NodeName.VERIFICATION,
        reason="Web search succeeded. Proceeding to verification.",
    )


def route_after_verification(
    state: ResearchWorkflowState,
    confidence_threshold: float = 0.6,
    max_retries: int = 2,
) -> RoutingDecision:
    """Route after verification: loop back to research if verification failed.

    Guards against infinite loops with a retry counter on the research node.
    """
    retry_count = state.get_retry_count(NodeName.RESEARCH)

    if not state.verification_passed and retry_count < max_retries:
        return RoutingDecision(
            next_node=NodeName.RESEARCH,
            reason=(
                f"Verification failed (confidence {state.confidence_score:.2f} "
                f"< {confidence_threshold:.2f}). "
                f"Retrying research (attempt {retry_count + 1}/{max_retries})."
            ),
            metadata={"confidence_score": state.confidence_score, "retry": retry_count + 1},
        )

    return RoutingDecision(
        next_node=NodeName.WRITER,
        reason=("Verification passed or max retries exhausted. Routing to writer."),
    )


def route_after_critic(
    state: ResearchWorkflowState,
    score_threshold: float = 0.7,
    max_retries: int = 2,
) -> RoutingDecision:
    """Route after critic: loop back to writer if score is below threshold."""
    retry_count = state.get_retry_count(NodeName.WRITER)

    if state.critic_score < score_threshold and retry_count < max_retries:
        return RoutingDecision(
            next_node=NodeName.WRITER,
            reason=(
                f"Critic score {state.critic_score:.2f} < threshold {score_threshold:.2f}. "
                f"Sending back to writer (attempt {retry_count + 1}/{max_retries})."
            ),
            metadata={"critic_score": state.critic_score, "retry": retry_count + 1},
        )

    return RoutingDecision(
        next_node=NodeName.CITATION,
        reason=(
            f"Critic score {state.critic_score:.2f} >= threshold or max retries. "
            "Routing to citation."
        ),
    )


def route_for_human_approval(
    state: ResearchWorkflowState,
    approval_enabled: bool = False,
) -> RoutingDecision:
    """Route to human approval node if approval is required."""
    if approval_enabled and not state.human_approved:
        return RoutingDecision(
            next_node=NodeName.HUMAN_APPROVAL,
            reason="Human approval required before proceeding.",
        )
    return RoutingDecision(
        next_node=NodeName.WRITER,
        reason="Human approval not required or already granted.",
    )


# ── Router classes ────────────────────────────────────────────────────────────


class ConditionalRouter:
    """Callable router compatible with LangGraph conditional_edges.

    Usage::

        graph.add_conditional_edges(
            "retrieval",
            router.after_retrieval,
            {"web_search": "web_search", "verification": "verification"},
        )
    """

    def __init__(
        self,
        confidence_threshold: float = 0.5,
        critic_threshold: float = 0.7,
        verification_threshold: float = 0.6,
        max_research_retries: int = 2,
        max_writer_retries: int = 2,
        max_web_search_retries: int = 2,
        approval_enabled: bool = False,
    ) -> None:
        self.confidence_threshold = confidence_threshold
        self.critic_threshold = critic_threshold
        self.verification_threshold = verification_threshold
        self.max_research_retries = max_research_retries
        self.max_writer_retries = max_writer_retries
        self.max_web_search_retries = max_web_search_retries
        self.approval_enabled = approval_enabled

    def after_retrieval(self, state: ResearchWorkflowState) -> str:
        decision = route_after_retrieval(
            state,
            confidence_threshold=self.confidence_threshold,
            max_retries=self.max_web_search_retries,
        )
        log.info("routing.after_retrieval", next=decision.next_node, reason=decision.reason)
        return decision.next_node

    def after_web_search(self, state: ResearchWorkflowState) -> str:
        decision = route_after_web_search(state)
        log.info("routing.after_web_search", next=decision.next_node, reason=decision.reason)
        return decision.next_node

    def after_verification(self, state: ResearchWorkflowState) -> str:
        decision = route_after_verification(
            state,
            confidence_threshold=self.verification_threshold,
            max_retries=self.max_research_retries,
        )
        log.info("routing.after_verification", next=decision.next_node, reason=decision.reason)
        return decision.next_node

    def after_critic(self, state: ResearchWorkflowState) -> str:
        decision = route_after_critic(
            state,
            score_threshold=self.critic_threshold,
            max_retries=self.max_writer_retries,
        )
        log.info("routing.after_critic", next=decision.next_node, reason=decision.reason)
        return decision.next_node

    def after_verification_with_approval(self, state: ResearchWorkflowState) -> str:
        decision = route_after_verification(
            state,
            confidence_threshold=self.verification_threshold,
            max_retries=self.max_research_retries,
        )
        if decision.next_node == NodeName.WRITER:
            approval_decision = route_for_human_approval(state, self.approval_enabled)
            if approval_decision.next_node == NodeName.HUMAN_APPROVAL:
                decision = approval_decision
        log.info(
            "routing.after_verification_approval",
            next=decision.next_node,
            reason=decision.reason,
        )
        return decision.next_node


class ResearchWorkflowRouter(ConditionalRouter):
    """Domain-specific router for the research workflow with named route maps.

    Each method returns a string key that LangGraph maps to the actual node.
    The mapping dicts are passed to ``add_conditional_edges``.
    """

    RETRIEVAL_ROUTES: ClassVar[dict[str, str]] = {
        NodeName.WEB_SEARCH: NodeName.WEB_SEARCH,
        NodeName.VERIFICATION: NodeName.VERIFICATION,
    }

    WEB_SEARCH_ROUTES: ClassVar[dict[str, str]] = {
        NodeName.VERIFICATION: NodeName.VERIFICATION,
    }

    VERIFICATION_ROUTES: ClassVar[dict[str, str]] = {
        NodeName.RESEARCH: NodeName.RESEARCH,
        NodeName.WRITER: NodeName.WRITER,
        NodeName.HUMAN_APPROVAL: NodeName.HUMAN_APPROVAL,
    }

    VERIFICATION_ROUTES_NO_APPROVAL: ClassVar[dict[str, str]] = {
        NodeName.RESEARCH: NodeName.RESEARCH,
        NodeName.WRITER: NodeName.WRITER,
    }

    CRITIC_ROUTES: ClassVar[dict[str, str]] = {
        NodeName.WRITER: NodeName.WRITER,
        NodeName.CITATION: NodeName.CITATION,
    }
