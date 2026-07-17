from unittest.mock import AsyncMock, patch

import pytest

from app.agents.errors import ProviderError
from app.agents.providers import (
    GeminiProvider,
    LiteLLMProvider,
    LLMMessage,
    MockLLMProvider,
)


@pytest.mark.asyncio
async def test_mock_llm_provider() -> None:
    provider = MockLLMProvider(default_response="Custom mock reply")
    messages = [
        LLMMessage(role="user", content="Hello LLM"),
    ]

    response = await provider.generate(messages, model_name="mock-model")

    assert response.content == "Custom mock reply"
    assert response.role == "assistant"
    assert len(provider.history) == 1
    assert provider.history[0][0].content == "Hello LLM"


@pytest.mark.asyncio
@patch("litellm.acompletion")
async def test_litellm_provider_success(mock_acompletion) -> None:
    # Setup mock response
    mock_response = AsyncMock()
    mock_choice = AsyncMock()
    mock_message = AsyncMock()
    mock_message.content = "LiteLLM response content"
    mock_message.role = "assistant"
    mock_message.tool_calls = None
    mock_choice.message = mock_message
    mock_response.choices = [mock_choice]

    mock_usage = AsyncMock()
    mock_usage.prompt_tokens = 42
    mock_usage.completion_tokens = 24
    mock_response.usage = mock_usage

    mock_acompletion.return_value = mock_response

    provider = LiteLLMProvider()
    messages = [
        LLMMessage(role="system", content="System instruction"),
        LLMMessage(role="user", content="Hello"),
    ]

    result = await provider.generate(messages, model_name="gpt-4o")

    assert result.content == "LiteLLM response content"
    assert result.prompt_tokens == 42
    assert result.completion_tokens == 24

    # Check that acompletion was called with converted dicts
    mock_acompletion.assert_called_once_with(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "System instruction"},
            {"role": "user", "content": "Hello"},
        ],
        temperature=0.1,
    )


@pytest.mark.asyncio
@patch("litellm.acompletion")
async def test_litellm_provider_exception(mock_acompletion) -> None:
    mock_acompletion.side_effect = RuntimeError("API connection failure")

    provider = LiteLLMProvider()
    messages = [LLMMessage(role="user", content="Hello")]

    with pytest.raises(ProviderError) as exc_info:
        await provider.generate(messages, model_name="gpt-4o")
    assert "LiteLLM generation failed" in str(exc_info.value)


@pytest.mark.asyncio
@patch("litellm.acompletion")
async def test_gemini_provider_auto_prefix(mock_acompletion) -> None:
    mock_response = AsyncMock()
    mock_choice = AsyncMock()
    mock_message = AsyncMock()
    mock_message.content = "Gemini Response"
    mock_message.role = "assistant"
    mock_choice.message = mock_message
    mock_response.choices = [mock_choice]
    mock_response.usage = None
    mock_acompletion.return_value = mock_response

    provider = GeminiProvider()
    messages = [LLMMessage(role="user", content="Hello")]

    # 1. Calling without gemini/ prefix
    await provider.generate(messages, model_name="gemini-2.5-flash")

    # Should automatically prepend 'gemini/'
    mock_acompletion.assert_called_with(
        model="gemini/gemini-2.5-flash",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.1,
    )
