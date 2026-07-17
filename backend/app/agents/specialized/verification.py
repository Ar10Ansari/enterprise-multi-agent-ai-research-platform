"""VerificationAgent implementation for evidence cross-validation and conflict detection."""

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


class VerificationAgent(BaseSpecializedAgent):
    """Cross-validates evidence, detects conflicting claims, and computes confidence scores."""

    DEFAULT_METADATA = AgentMetadata(
        name="verifier",
        description="Cross-validates information and computes confidence scores.",
    )
    DEFAULT_CAPABILITIES = AgentCapabilities()
    DEFAULT_CONFIG = AgentConfiguration(temperature=0.1)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not self.prompt_registry.get("verification_system"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="verification_system",
                    template=(
                        "You are an expert Verification Agent. Your job is to verify "
                        "statements and evidence.\n"
                        "Format your response as a JSON object containing:\n"
                        "{{\n"
                        '  "conflicts": [\n'
                        '    {{"claim_a": "string", "claim_b": "string", '
                        '"description": "string"}}\n'
                        "  ],\n"
                        '  "confidence_score": 0.0,\n'
                        '  "cross_validated_evidence": [\n'
                        '    {{"claim": "string", "verified": true, "sources": ["string"]}}\n'
                        "  ]\n"
                        "}}"
                    ),
                    required_variables=[],
                )
            )
        if not self.prompt_registry.get("verification_user"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="verification_user",
                    template="Evidence: {evidence}",
                    required_variables=["evidence"],
                )
            )

    async def _execute(
        self,
        state: AgentState,
        exec_ctx: AgentExecutionContext,
    ) -> dict[str, Any]:
        evidence = state.get("evidence")
        if not evidence:
            raise AgentConfigurationError("VerificationAgent requires 'evidence' in state data.")

        system_prompt = self.prompt_registry.render_prompt("verification_system")
        user_prompt = self.prompt_registry.render_prompt(
            "verification_user",
            evidence=str(evidence),
        )

        response = await self._query_llm(system_prompt, user_prompt)
        parsed = self._parse_json(response.content)

        parsed["prompt_tokens"] = response.prompt_tokens
        parsed["completion_tokens"] = response.completion_tokens
        return parsed
