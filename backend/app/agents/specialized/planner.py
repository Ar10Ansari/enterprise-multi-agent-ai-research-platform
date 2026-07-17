"""PlannerAgent implementation for breaking down complex research goals into prioritized tasks."""

from __future__ import annotations

from typing import Any

from app.agents.base import (
    AgentCapabilities,
    AgentConfiguration,
    AgentExecutionContext,
    AgentMetadata,
    AgentState,
)
from app.agents.errors import AgentConfigurationError
from app.agents.prompts import PromptTemplate
from app.agents.specialized.base import BaseSpecializedAgent


class PlannerAgent(BaseSpecializedAgent):
    """Breaks down complex goals, generates task dependency graphs, and prioritizes them."""

    DEFAULT_METADATA = AgentMetadata(
        name="planner",
        description="Breaks complex research goals into prioritized, dependent tasks.",
    )
    DEFAULT_CAPABILITIES = AgentCapabilities()
    DEFAULT_CONFIG = AgentConfiguration(temperature=0.1)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        # Register default prompts if not already present
        if not self.prompt_registry.get("planner_system"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="planner_system",
                    template=(
                        "You are an expert Planner Agent. Your job is to take a "
                        "complex research goal and break it down into a list of "
                        "executable tasks with dependencies and priorities.\n"
                        "Format your response as a JSON object containing:\n"
                        "{{\n"
                        '  "tasks": [\n'
                        '    {{"id": "string", "description": "string", '
                        '"priority": "low|medium|high", '
                        '"dependencies": ["string"]}}\n'
                        "  ],\n"
                        '  "dependency_graph": {{\n'
                        '    "task_id": ["dependency_id"]\n'
                        "  }},\n"
                        '  "priorities": ["task_id_ordered_by_priority"]\n'
                        "}}"
                    ),
                    required_variables=[],
                )
            )
        if not self.prompt_registry.get("planner_user"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="planner_user",
                    template="Research Goal: {goal}",
                    required_variables=["goal"],
                )
            )

    async def _execute(
        self,
        state: AgentState,
        exec_ctx: AgentExecutionContext,
    ) -> dict[str, Any]:
        goal = state.get("goal")
        if not goal:
            raise AgentConfigurationError("PlannerAgent requires 'goal' in state data.")

        system_prompt = self.prompt_registry.render_prompt("planner_system")
        user_prompt = self.prompt_registry.render_prompt("planner_user", goal=goal)

        response = await self._query_llm(system_prompt, user_prompt)
        parsed = self._parse_json(response.content)

        # Extract tokens for metrics
        parsed["prompt_tokens"] = response.prompt_tokens
        parsed["completion_tokens"] = response.completion_tokens
        return parsed
