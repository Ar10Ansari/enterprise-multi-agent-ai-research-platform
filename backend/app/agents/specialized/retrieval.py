"""RetrievalAgent implementation for knowledge retrieval and hybrid/vector search."""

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


class RetrievalAgent(BaseSpecializedAgent):
    """Retrieves relevant knowledge using vector search and hybrid search interfaces."""

    DEFAULT_METADATA = AgentMetadata(
        name="retriever",
        description="Retrieves relevant knowledge from vector and hybrid databases.",
    )
    DEFAULT_CAPABILITIES = AgentCapabilities(allowed_tools=["vector_search"])
    DEFAULT_CONFIG = AgentConfiguration(temperature=0.1)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not self.prompt_registry.get("retrieval_system"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="retrieval_system",
                    template=(
                        "You are an expert Retrieval Agent. Your job is to take a "
                        "search request, process it to target vector and text indexes, "
                        "and return structured search results.\n"
                        "Format your response as a JSON object containing:\n"
                        "{{\n"
                        '  "results": [\n'
                        '    {{"title": "string", "content": "string", '
                        '"score": 0.0, "source": "string"}}\n'
                        "  ],\n"
                        '  "query": "string"\n'
                        "}}"
                    ),
                    required_variables=[],
                )
            )
        if not self.prompt_registry.get("retrieval_user"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="retrieval_user",
                    template="Search Request: {query}",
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
            raise AgentConfigurationError("RetrievalAgent requires 'query' in state data.")

        # Optionally use the vector_search tool directly if available
        results_from_tool = []
        if self.tool_executor and "vector_search" in self.capabilities.allowed_tools:
            try:
                tool_res = await self.tool_executor.execute(
                    tool_name="vector_search",
                    args={"query": query},
                    agent_capabilities=self.capabilities,
                    exec_ctx=exec_ctx,
                )
                if tool_res.status == "success" and isinstance(tool_res.data, list):
                    results_from_tool = tool_res.data
            except Exception:
                # Fallback to LLM if tool execution fails
                pass

        system_prompt = self.prompt_registry.render_prompt("retrieval_system")
        # Injects tool results if available to assist LLM synthesization
        user_prompt_data = f"Query: {query}"
        if results_from_tool:
            user_prompt_data += f"\nRaw results to format: {results_from_tool}"

        user_prompt = self.prompt_registry.render_prompt("retrieval_user", query=user_prompt_data)

        response = await self._query_llm(system_prompt, user_prompt)
        parsed = self._parse_json(response.content)

        parsed["prompt_tokens"] = response.prompt_tokens
        parsed["completion_tokens"] = response.completion_tokens
        return parsed
