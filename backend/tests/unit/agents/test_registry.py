import pytest

from app.agents.base import (
    AgentCapabilities,
    AgentConfiguration,
    AgentMetadata,
    BaseAgent,
)
from app.agents.errors import AgentRegistryError
from app.agents.registry import AgentFactory, AgentLoader, AgentRegistry


class MockRegistryAgent(BaseAgent):
    """Mock agent used to verify registration and loading."""

    DEFAULT_METADATA = AgentMetadata(
        name="mock_registry_agent",
        description="A mock agent for registration tests",
    )
    DEFAULT_CAPABILITIES = AgentCapabilities(allowed_tools=["mock_tool"])
    DEFAULT_CONFIG = AgentConfiguration(temperature=0.7)

    async def _execute(self, state, exec_ctx) -> dict:
        return {}


def test_agent_registry() -> None:
    registry = AgentRegistry()
    registry.register("mock_agent", MockRegistryAgent)

    assert registry.get("mock_agent") == MockRegistryAgent
    assert "mock_agent" in registry.list_agents()

    # Try duplicate registration
    with pytest.raises(AgentRegistryError):
        registry.register("mock_agent", MockRegistryAgent)


def test_agent_factory_successful_creation() -> None:
    registry = AgentRegistry()
    registry.register("mock_agent", MockRegistryAgent)

    factory = AgentFactory(registry)

    # Create with default class attributes
    agent = factory.create_agent("mock_agent")

    assert agent.metadata.name == "mock_registry_agent"
    assert agent.capabilities.allowed_tools == ["mock_tool"]
    assert agent.config.temperature == 0.7

    # Create with overrides
    custom_config = AgentConfiguration(temperature=0.2)
    custom_agent = factory.create_agent("mock_agent", config_override=custom_config)
    assert custom_agent.config.temperature == 0.2


def test_agent_factory_unregistered_creation() -> None:
    registry = AgentRegistry()
    factory = AgentFactory(registry)

    with pytest.raises(AgentRegistryError):
        factory.create_agent("nonexistent_agent")


def test_agent_loader() -> None:
    registry = AgentRegistry()
    registry.register("mock_agent", MockRegistryAgent)

    factory = AgentFactory(registry)
    loader = AgentLoader(factory)

    agent = loader.load_agent("mock_agent", config_override=AgentConfiguration(temperature=0.0))
    assert agent.config.temperature == 0.0
