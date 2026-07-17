import pytest

from app.agents.errors import AgentConfigurationError
from app.agents.prompts import PromptRegistry, PromptTemplate


def test_prompt_template_rendering() -> None:
    template = PromptTemplate(
        name="test_prompt",
        template="Hello {name}! Today is {day}.",
        required_variables=["name", "day"],
    )

    # Successful render
    rendered = template.render(name="Alice", day="Monday")
    assert rendered == "Hello Alice! Today is Monday."


def test_prompt_template_missing_vars() -> None:
    template = PromptTemplate(
        name="test_prompt",
        template="Hello {name}! Today is {day}.",
        required_variables=["name", "day"],
    )

    # Missing variable should raise ConfigurationError
    with pytest.raises(AgentConfigurationError) as exc_info:
        template.render(name="Alice")
    assert "missing required variables" in str(exc_info.value)


def test_prompt_registry() -> None:
    registry = PromptRegistry()
    template = PromptTemplate(
        name="greet",
        template="Hi {user}!",
        required_variables=["user"],
    )

    registry.register(template)

    assert registry.get("greet") == template
    assert registry.get("nonexistent") is None

    # Render direct from registry
    rendered = registry.render_prompt("greet", user="Bob")
    assert rendered == "Hi Bob!"

    # Attempt render nonexistent prompt
    with pytest.raises(AgentConfigurationError):
        registry.render_prompt("nonexistent", user="Bob")
