"""WebSearchAgent implementation for execution of web queries and normalisation of results."""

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


class WebSearchAgent(BaseSpecializedAgent):
    """Executes web queries via search provider tools and normalizes search results."""

    DEFAULT_METADATA = AgentMetadata(
        name="web_searcher",
        description="Searches the web and normalizes search results.",
    )
    DEFAULT_CAPABILITIES = AgentCapabilities(allowed_tools=["web_search"])
    DEFAULT_CONFIG = AgentConfiguration(temperature=0.1)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not self.prompt_registry.get("web_search_system"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="web_search_system",
                    template=(
                        "You are an expert Web Search Agent. Your job is to compile "
                        "relevant web findings into a standardized format.\n"
                        "Format your response as a JSON object containing:\n"
                        "{{\n"
                        '  "results": [\n'
                        '    {{"title": "string", "url": "string", "snippet": "string"}}\n'
                        "  ],\n"
                        '  "query": "string"\n'
                        "}}"
                    ),
                    required_variables=[],
                )
            )
        if not self.prompt_registry.get("web_search_user"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="web_search_user",
                    template="Web Query: {query}",
                    required_variables=["query"],
                )
            )

    async def _execute(
        self,
        state: AgentState,
        exec_ctx: AgentExecutionContext,
    ) -> dict[str, Any]:
        query = state.get("query")
        if not query:
            raise AgentConfigurationError("WebSearchAgent requires 'query' in state data.")

        # Try to use web_search tool if configured
        results_from_tool = []
        if self.tool_executor and "web_search" in self.capabilities.allowed_tools:
            try:
                tool_res = await self.tool_executor.execute(
                    tool_name="web_search",
                    args={"query": query},
                    agent_capabilities=self.capabilities,
                    exec_ctx=exec_ctx,
                )
                if tool_res.status == "success" and isinstance(tool_res.data, list):
                    results_from_tool = tool_res.data
            except Exception:
                pass

        system_prompt = self.prompt_registry.render_prompt("web_search_system")
        user_prompt_data = f"Query: {query}"
        if results_from_tool:
            user_prompt_data += f"\nRaw search results: {results_from_tool}"

        user_prompt = self.prompt_registry.render_prompt("web_search_user", query=user_prompt_data)

        response = await self._query_llm(system_prompt, user_prompt)
        parsed = self._parse_json(response.content)

        parsed["prompt_tokens"] = response.prompt_tokens
        parsed["completion_tokens"] = response.completion_tokens
        return parsed
