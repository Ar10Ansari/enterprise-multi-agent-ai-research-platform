"""ResearchAgent implementation for step-by-step reasoning and tool-calling execution."""

from __future__ import annotations

from typing import Any

from app.agents.base import (
    AgentCapabilities,
    AgentConfiguration,
    AgentExecutionContext,
    AgentMetadata,
    AgentState,
)
from app.agents.errors import AgentConfigurationError, AgentExecutionError
from app.agents.prompts import PromptTemplate
from app.agents.providers import LLMMessage
from app.agents.specialized.base import BaseSpecializedAgent


class ResearchAgent(BaseSpecializedAgent):
    """Executes ReAct step-by-step reasoning, invoking tools and synthesizing findings."""

    DEFAULT_METADATA = AgentMetadata(
        name="researcher",
        description=(
            "Performs structured research, coordinates tools, and outputs structured findings."
        ),
    )
    DEFAULT_CAPABILITIES = AgentCapabilities(allowed_tools=["*"])
    DEFAULT_CONFIG = AgentConfiguration(temperature=0.1, max_iterations=5)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        # Register default prompts if not already present
        if not self.prompt_registry.get("research_system"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="research_system",
                    template=(
                        "You are an expert Research Agent. Your job is to analyze "
                        "the research topic, reason about it step-by-step, utilize "
                        "tools to collect info, and output structured findings.\n"
                        "Format your final response as a JSON object containing:\n"
                        "{{\n"
                        '  "reasoning": "string detailing your thinking",\n'
                        '  "findings": [\n'
                        '    {{"claim": "string", "evidence": "string", '
                        '"confidence": "low|medium|high"}}\n'
                        "  ],\n"
                        '  "structured_research": {{\n'
                        '    "title": "string",\n'
                        '    "sections": [{{"heading": "string", '
                        '"content": "string"}}]\n'
                        "  }}\n"
                        "}}"
                    ),
                    required_variables=[],
                )
            )
        if not self.prompt_registry.get("research_user"):
            self.prompt_registry.register(
                PromptTemplate(
                    name="research_user",
                    template="Research Topic: {query}",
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
            raise AgentConfigurationError("ResearchAgent requires 'query' in state data.")

        system_prompt = self.prompt_registry.render_prompt("research_system")
        user_prompt = self.prompt_registry.render_prompt("research_user", query=query)

        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_prompt),
        ]

        total_prompt_tokens = 0
        total_completion_tokens = 0

        # Optional tools registration
        tools_schema = state.get("tools_schema")

        iterations = 0
        max_iters = self.config.max_iterations

        while iterations < max_iters:
            exec_ctx.check_constraints()
            response = await self.provider.generate(
                messages=messages,
                model_name=self.config.model_name,
                temperature=self.config.temperature,
                tools=tools_schema,
            )
            total_prompt_tokens += response.prompt_tokens
            total_completion_tokens += response.completion_tokens

            messages.append(
                LLMMessage(
                    role="assistant",
                    content=response.content,
                    tool_calls=response.tool_calls,
                )
            )

            if response.tool_calls and self.tool_executor:
                for tc in response.tool_calls:
                    exec_ctx.check_constraints()
                    func = tc.get("function", {})
                    tool_name = func.get("name")
                    import json

                    try:
                        args = json.loads(func.get("arguments", "{}"))
                    except ValueError:
                        args = {}

                    tool_res = await self.tool_executor.execute(
                        tool_name=tool_name,
                        args=args,
                        agent_capabilities=self.capabilities,
                        exec_ctx=exec_ctx,
                    )
                    # Append tool response
                    messages.append(
                        LLMMessage(
                            role="tool",
                            name=tool_name,
                            content=str(tool_res.data),
                        )
                    )
                iterations += 1
            else:
                break
        else:
            raise AgentExecutionError("ResearchAgent exceeded maximum tool-calling iterations.")

        # Parse structured response
        last_content = messages[-1].content
        parsed = self._parse_json(last_content)
        parsed["prompt_tokens"] = total_prompt_tokens
        parsed["completion_tokens"] = total_completion_tokens
        return parsed
