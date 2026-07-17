"""WriterAgent implementation for compiling reports into Markdown, JSON, and HTML formats."""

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


class WriterAgent(BaseSpecializedAgent):
    """Generates professional reports supporting Markdown, JSON, and HTML output formats."""

    DEFAULT_METADATA = AgentMetadata(
        name="writer",
        description="Generates polished research reports in Markdown, JSON, and HTML.",
    )
    DEFAULT_CAPABILITIES = AgentCapabilities()
    DEFAULT_CONFIG = AgentConfiguration(temperature=0.2)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not self.prompt_registry.get("writer_system"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="writer_system",
                    template=(
                        "You are an expert Writer Agent. Your job is to compile research findings "
                        "into professional report representations.\n"
                        "Format your response as a JSON object containing:\n"
                        "{{\n"
                        '  "markdown": "string containing Markdown layout",\n'
                        '  "json": {{\n'
                        '    "title": "string",\n'
                        '    "summary": "string",\n'
                        '    "sections": [{{"heading": "string", "paragraphs": ["string"]}}]\n'
                        "  }},\n"
                        '  "html": "string containing HTML layout"\n'
                        "}}"
                    ),
                    required_variables=[],
                )
            )
        if not self.prompt_registry.get("writer_user"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="writer_user",
                    template="Research findings: {content}",
                    required_variables=["content"],
                )
            )

    async def _execute(
        self,
        state: AgentState,
        exec_ctx: AgentExecutionContext,
    ) -> dict[str, Any]:
        content = state.get("content")
        if not content:
            raise AgentConfigurationError("WriterAgent requires 'content' in state data.")

        system_prompt = self.prompt_registry.render_prompt("writer_system")
        user_prompt = self.prompt_registry.render_prompt("writer_user", content=str(content))

        response = await self._query_llm(system_prompt, user_prompt)
        parsed = self._parse_json(response.content)

        parsed["prompt_tokens"] = response.prompt_tokens
        parsed["completion_tokens"] = response.completion_tokens
        return parsed
