"""LLM provider abstraction and implementations (LiteLLM, Gemini, Mock)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from app.agents.errors import ProviderError
from app.config.logging import get_logger

log = get_logger(__name__)


class LLMMessage(BaseModel):
    """Represents a chat message sent to or received from an LLM."""

    role: str = Field(pattern="^(system|user|assistant|tool)$")
    content: str = Field(default="")
    name: str | None = Field(default=None)
    tool_calls: list[dict[str, Any]] | None = Field(default=None)


class LLMResponse(BaseModel):
    """Unified response envelope returned by all LLM providers."""

    content: str = Field(default="")
    role: str = Field(default="assistant")
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    tool_calls: list[dict[str, Any]] | None = Field(default=None)


class BaseLLMProvider(ABC):
    """Abstract base class representing an LLM Provider."""

    @abstractmethod
    async def generate(
        self,
        messages: list[LLMMessage],
        model_name: str,
        temperature: float = 0.1,
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        """Query the LLM asynchronously and return a unified response."""
        pass


class LiteLLMProvider(BaseLLMProvider):
    """LLM provider using LiteLLM for universal model access."""

    async def generate(
        self,
        messages: list[LLMMessage],
        model_name: str,
        temperature: float = 0.1,
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        import litellm

        # Convert to LiteLLM format
        formatted_messages = []
        for msg in messages:
            msg_dict = {"role": msg.role, "content": msg.content}
            if msg.name:
                msg_dict["name"] = msg.name
            if msg.tool_calls:
                msg_dict["tool_calls"] = msg.tool_calls
            formatted_messages.append(msg_dict)

        kwargs: dict[str, Any] = {
            "model": model_name,
            "messages": formatted_messages,
            "temperature": temperature,
        }

        # Wire in tools if provided
        if tools:
            kwargs["tools"] = tools

        try:
            # Disable telemetry and warning prompts for clean logs
            litellm.telemetry = False
            response = await litellm.acompletion(**kwargs)

            choice = response.choices[0]
            message = choice.message
            content = message.content or ""
            role = message.role or "assistant"

            # Parse tool calls if returned
            tool_calls = None
            if hasattr(message, "tool_calls") and message.tool_calls:
                tool_calls = [
                    {
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in message.tool_calls
                ]

            # Parse token usage
            usage = getattr(response, "usage", None)
            prompt_tokens = usage.prompt_tokens if usage else 0
            completion_tokens = usage.completion_tokens if usage else 0

            return LLMResponse(
                content=content,
                role=role,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                tool_calls=tool_calls,
            )
        except Exception as e:
            log.error("litellm.generation.failed", model=model_name, error=str(e))
            raise ProviderError(f"LiteLLM generation failed: {e}") from e


class GeminiProvider(LiteLLMProvider):
    """Google Gemini specific provider wrapper over LiteLLM."""

    async def generate(
        self,
        messages: list[LLMMessage],
        model_name: str,
        temperature: float = 0.1,
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        # Enforce Gemini prefix for safety
        if not model_name.startswith("gemini/"):
            log.warning(
                "gemini.provider.auto_prefix",
                original_model=model_name,
                prefixed=f"gemini/{model_name}",
            )
            model_name = f"gemini/{model_name}"

        return await super().generate(
            messages=messages,
            model_name=model_name,
            temperature=temperature,
            tools=tools,
        )


class MockLLMProvider(BaseLLMProvider):
    """Mock LLM Provider for isolated and deterministic unit testing."""

    def __init__(
        self,
        default_response: str = "Mocked LLM Response",
        default_tool_calls: list[dict[str, Any]] | None = None,
        responses: list[str] | None = None,
    ) -> None:
        self.default_response = default_response
        self.default_tool_calls = default_tool_calls
        self.responses = responses or []
        self.history: list[list[LLMMessage]] = []
        self._response_idx = 0

    async def generate(
        self,
        messages: list[LLMMessage],
        model_name: str,
        temperature: float = 0.1,
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        self.history.append(messages)

        content = self.default_response
        if self._response_idx < len(self.responses):
            content = self.responses[self._response_idx]
            self._response_idx += 1

        # Basic mock reply
        return LLMResponse(
            content=content,
            role="assistant",
            prompt_tokens=10,
            completion_tokens=15,
            tool_calls=self.default_tool_calls,
        )
