"""Unit tests for conditional routing logic (pure functions + router class)."""

from __future__ import annotations

import pytest

from app.orchestration.routing import (
    ConditionalRouter,
    NodeName,
    route_after_critic,
    route_after_retrieval,
    route_after_verification,
    route_after_web_search,
    route_for_human_approval,
)
from app.orchestration.state import ResearchWorkflowState

pytestmark = pytest.mark.unit


class TestRouteAfterRetrieval:
    def test_low_confidence_routes_to_web_search(self):
        state = ResearchWorkflowState(retrieval_confidence=0.2)
        decision = route_after_retrieval(state, confidence_threshold=0.5, max_retries=2)
        assert decision.next_node == NodeName.WEB_SEARCH

    def test_high_confidence_routes_to_verification(self):
        state = ResearchWorkflowState(retrieval_confidence=0.8)
        decision = route_after_retrieval(state, confidence_threshold=0.5)
        assert decision.next_node == NodeName.VERIFICATION

    def test_max_retries_forces_verification(self):
        state = ResearchWorkflowState(
            retrieval_confidence=0.1,
            retry_counts={NodeName.WEB_SEARCH: 2},
        )
        decision = route_after_retrieval(state, confidence_threshold=0.5, max_retries=2)
        assert decision.next_node == NodeName.VERIFICATION

    def test_threshold_boundary_exact_match_passes(self):
        state = ResearchWorkflowState(retrieval_confidence=0.5)
        decision = route_after_retrieval(state, confidence_threshold=0.5)
        assert decision.next_node == NodeName.VERIFICATION


class TestRouteAfterWebSearch:
    def test_failed_search_continues_to_verification(self):
        state = ResearchWorkflowState(web_search_failed=True)
        decision = route_after_web_search(state)
        assert decision.next_node == NodeName.VERIFICATION
        assert "failed" in decision.reason.lower()

    def test_success_routes_to_verification(self):
        state = ResearchWorkflowState(web_search_failed=False)
        decision = route_after_web_search(state)
        assert decision.next_node == NodeName.VERIFICATION


class TestRouteAfterVerification:
    def test_failed_verification_routes_back_to_research(self):
        state = ResearchWorkflowState(
            verification_passed=False,
            confidence_score=0.3,
        )
        decision = route_after_verification(state, confidence_threshold=0.6, max_retries=2)
        assert decision.next_node == NodeName.RESEARCH

    def test_passed_verification_routes_to_writer(self):
        state = ResearchWorkflowState(
            verification_passed=True,
            confidence_score=0.9,
        )
        decision = route_after_verification(state)
        assert decision.next_node == NodeName.WRITER

    def test_max_retries_reached_proceeds_to_writer(self):
        state = ResearchWorkflowState(
            verification_passed=False,
            confidence_score=0.2,
            retry_counts={NodeName.RESEARCH: 2},
        )
        decision = route_after_verification(state, max_retries=2)
        assert decision.next_node == NodeName.WRITER


class TestRouteAfterCritic:
    def test_low_score_routes_to_writer(self):
        state = ResearchWorkflowState(critic_score=0.3)
        decision = route_after_critic(state, score_threshold=0.7, max_retries=2)
        assert decision.next_node == NodeName.WRITER

    def test_high_score_routes_to_citation(self):
        state = ResearchWorkflowState(critic_score=0.9)
        decision = route_after_critic(state, score_threshold=0.7)
        assert decision.next_node == NodeName.CITATION

    def test_max_retries_proceeds_to_citation(self):
        state = ResearchWorkflowState(
            critic_score=0.1,
            retry_counts={NodeName.WRITER: 2},
        )
        decision = route_after_critic(state, score_threshold=0.7, max_retries=2)
        assert decision.next_node == NodeName.CITATION


class TestRouteForHumanApproval:
    def test_approval_disabled_skips_approval(self):
        state = ResearchWorkflowState(human_approved=False)
        decision = route_for_human_approval(state, approval_enabled=False)
        assert decision.next_node == NodeName.WRITER

    def test_approval_enabled_pending_routes_to_approval(self):
        state = ResearchWorkflowState(human_approved=False)
        decision = route_for_human_approval(state, approval_enabled=True)
        assert decision.next_node == NodeName.HUMAN_APPROVAL

    def test_approval_enabled_not_pending_skips(self):
        state = ResearchWorkflowState(human_approved=True)
        decision = route_for_human_approval(state, approval_enabled=True)
        assert decision.next_node == NodeName.WRITER


class TestConditionalRouter:
    @pytest.fixture()
    def router(self) -> ConditionalRouter:
        return ConditionalRouter(
            confidence_threshold=0.5,
            critic_threshold=0.7,
            verification_threshold=0.6,
        )

    def test_after_retrieval_low_conf(self, router: ConditionalRouter):
        state = ResearchWorkflowState(retrieval_confidence=0.1)
        assert router.after_retrieval(state) == NodeName.WEB_SEARCH

    def test_after_web_search_always_verification(self, router: ConditionalRouter):
        state = ResearchWorkflowState(web_search_failed=False)
        assert router.after_web_search(state) == NodeName.VERIFICATION

    def test_after_verification_pass(self, router: ConditionalRouter):
        state = ResearchWorkflowState(verification_passed=True, confidence_score=0.9)
        assert router.after_verification(state) == NodeName.WRITER

    def test_after_critic_pass(self, router: ConditionalRouter):
        state = ResearchWorkflowState(critic_score=0.95)
        assert router.after_critic(state) == NodeName.CITATION
