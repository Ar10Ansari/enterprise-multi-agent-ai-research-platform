"""Prompt template rendering and registry management."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.agents.errors import AgentConfigurationError


class PromptTemplate(BaseModel):
    """Represents a template for generating prompts with variable placeholders."""

    name: str = Field(min_length=1)
    template: str = Field(min_length=1)
    required_variables: list[str] = Field(default_factory=list)

    def render(self, **kwargs: Any) -> str:
        """Render the prompt template with variables, validating required variables."""
        missing = [var for var in self.required_variables if var not in kwargs]
        if missing:
            raise AgentConfigurationError(
                f"Cannot render prompt '{self.name}': missing required variables: {missing}"
            )

        # Standard python string format rendering
        try:
            return self.template.format(**kwargs)
        except KeyError as e:
            raise AgentConfigurationError(
                f"KeyError during template rendering for '{self.name}': {e}"
            ) from e


class PromptRegistry:
    """Registry containing reusable prompt templates."""

    def __init__(self) -> None:
        self._templates: dict[str, PromptTemplate] = {}

    def register(self, template: PromptTemplate) -> None:
        """Register a new PromptTemplate."""
        self._templates[template.name] = template

    def get(self, name: str) -> PromptTemplate | None:
        """Retrieve a PromptTemplate by name."""
        return self._templates.get(name)

    def render_prompt(self, name: str, **kwargs: Any) -> str:
        """Convenience method to retrieve and render a prompt in one call."""
        template = self.get(name)
        if not template:
            raise AgentConfigurationError(f"Prompt template '{name}' not found in registry.")
        return template.render(**kwargs)

    def clear(self) -> None:
        """Clear all registered templates."""
        self._templates.clear()
