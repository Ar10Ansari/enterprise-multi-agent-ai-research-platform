"""Base class and common utilities for specialized agents."""

from __future__ import annotations

import json
import re
from typing import Any

from app.agents.base import (
    AgentCapabilities,
    AgentConfiguration,
    AgentMetadata,
    BaseAgent,
)
from app.agents.errors import AgentExecutionError
from app.agents.prompts import PromptRegistry
from app.agents.providers import BaseLLMProvider, LLMMessage, LLMResponse
from app.agents.tools import ToolExecutor
from app.config.logging import get_logger

log = get_logger(__name__)


class BaseSpecializedAgent(BaseAgent):
    """Base class for all specialized agents, injecting LLM providers and registries."""

    def __init__(
        self,
        metadata: AgentMetadata,
        capabilities: AgentCapabilities,
        config: AgentConfiguration,
        provider: BaseLLMProvider,
        prompt_registry: PromptRegistry,
        tool_executor: ToolExecutor | None = None,
    ) -> None:
        super().__init__(metadata, capabilities, config)
        self.provider = provider
        self.prompt_registry = prompt_registry
        self.tool_executor = tool_executor

    async def _query_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        """Helper to generate an LLM response with system and user prompts."""
        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_prompt),
        ]
        return await self.provider.generate(
            messages=messages,
            model_name=self.config.model_name,
            temperature=self.config.temperature,
            tools=tools,
        )

    def _parse_json(self, text: str) -> dict[str, Any]:
        """Safely parse JSON from text, extracting from markdown code blocks if present."""
        cleaned = text.strip()
        # Look for code block wrapper
        match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL)
        if match:
            cleaned = match.group(1)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            log.error("json.parse.failed", text=text, error=str(e))
            raise AgentExecutionError(
                f"Failed to parse structured JSON from LLM response: {e}"
            ) from e
