"""CitationAgent implementation for bibliography formatting and source attribution tracking."""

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


class CitationAgent(BaseSpecializedAgent):
    """Formats citations, maintains source provenance, and tracks source attribution."""

    DEFAULT_METADATA = AgentMetadata(
        name="citation_manager",
        description="Tracks source provenance and structures inline citations and references.",
    )
    DEFAULT_CAPABILITIES = AgentCapabilities()
    DEFAULT_CONFIG = AgentConfiguration(temperature=0.1)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not self.prompt_registry.get("citation_system"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="citation_system",
                    template=(
                        "You are an expert Citation Agent. Your job is to format citations, "
                        "embed citation markers in the text, and maintain source provenance.\n"
                        "Format your response as a JSON object containing:\n"
                        "{{\n"
                        '  "citations": [\n'
                        '    {{"id": "string", "source": "string", '
                        '"url": "string", "citation_text": "string"}}\n'
                        "  ],\n"
                        '  "document_with_citations": "string detailing document content '
                        'with formatted inline citations"\n'
                        "}}"
                    ),
                    required_variables=[],
                )
            )
        if not self.prompt_registry.get("citation_user"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="citation_user",
                    template="Document: {document}\nSources: {sources}",
                    required_variables=["document", "sources"],
                )
            )

    async def _execute(
        self,
        state: AgentState,
        exec_ctx: AgentExecutionContext,
    ) -> dict[str, Any]:
        document = state.get("document")
        sources = state.get("sources")
        if not document or sources is None:
            raise AgentConfigurationError(
                "CitationAgent requires 'document' and 'sources' in state data."
            )

        system_prompt = self.prompt_registry.render_prompt("citation_system")
        user_prompt = self.prompt_registry.render_prompt(
            "citation_user", document=str(document), sources=str(sources)
        )

        response = await self._query_llm(system_prompt, user_prompt)
        parsed = self._parse_json(response.content)

        parsed["prompt_tokens"] = response.prompt_tokens
        parsed["completion_tokens"] = response.completion_tokens
        return parsed
