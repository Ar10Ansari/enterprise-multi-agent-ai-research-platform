"""CriticAgent implementation for output verification and hallucination detection."""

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


class CriticAgent(BaseSpecializedAgent):
    """Reviews factual quality, detects hallucinations, and outputs scores and recommendations."""

    DEFAULT_METADATA = AgentMetadata(
        name="critic",
        description="Critiques research outputs for factual accuracy and quality.",
    )
    DEFAULT_CAPABILITIES = AgentCapabilities()
    DEFAULT_CONFIG = AgentConfiguration(temperature=0.1)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not self.prompt_registry.get("critic_system"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="critic_system",
                    template=(
                        "You are an expert Critic Agent. Your job is to review research answers, "
                        "evaluate factual quality, identify hallucinations, and give "
                        "scoring and recommendations.\n"
                        "Format your response as a JSON object containing:\n"
                        "{{\n"
                        '  "hallucinations": [\n'
                        '    {{"statement": "string", "reason": "string"}}\n'
                        "  ],\n"
                        '  "factual_score": 0.0,\n'
                        '  "improvement_recommendations": ["string"]\n'
                        "}}"
                    ),
                    required_variables=[],
                )
            )
        if not self.prompt_registry.get("critic_user"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="critic_user",
                    template="Response: {response}\nReferences: {references}",
                    required_variables=["response", "references"],
                )
            )

    async def _execute(
        self,
        state: AgentState,
        exec_ctx: AgentExecutionContext,
    ) -> dict[str, Any]:
        response_text = state.get("response")
        references = state.get("references")
        if not response_text or references is None:
            raise AgentConfigurationError(
                "CriticAgent requires 'response' and 'references' in state data."
            )

        system_prompt = self.prompt_registry.render_prompt("critic_system")
        user_prompt = self.prompt_registry.render_prompt(
            "critic_user", response=str(response_text), references=str(references)
        )

        response = await self._query_llm(system_prompt, user_prompt)
        parsed = self._parse_json(response.content)

        parsed["prompt_tokens"] = response.prompt_tokens
        parsed["completion_tokens"] = response.completion_tokens
        return parsed
