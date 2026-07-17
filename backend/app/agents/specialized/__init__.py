"""Specialized agent implementations subclassing BaseAgent."""

from __future__ import annotations

from app.agents.specialized.base import BaseSpecializedAgent
from app.agents.specialized.citation import CitationAgent
from app.agents.specialized.critic import CriticAgent
from app.agents.specialized.planner import PlannerAgent
from app.agents.specialized.research import ResearchAgent
from app.agents.specialized.retrieval import RetrievalAgent
from app.agents.specialized.verification import VerificationAgent
from app.agents.specialized.web_search import WebSearchAgent
from app.agents.specialized.writer import WriterAgent

__all__ = [
    "BaseSpecializedAgent",
    "CitationAgent",
    "CriticAgent",
    "PlannerAgent",
    "ResearchAgent",
    "RetrievalAgent",
    "VerificationAgent",
    "WebSearchAgent",
    "WriterAgent",
]
