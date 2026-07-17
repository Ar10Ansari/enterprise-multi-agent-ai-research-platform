"""Registry, factory, and loader for managing and instantiating agents."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.agents.errors import AgentRegistryError

if TYPE_CHECKING:
    from app.agents.base import BaseAgent


class AgentRegistry:
    """Registry holding agent class definitions."""

    def __init__(self) -> None:
        self._registry: dict[str, type[BaseAgent]] = {}

    def register(self, name: str, agent_cls: type[BaseAgent]) -> None:
        """Register an agent class by name."""
        if name in self._registry:
            raise AgentRegistryError(f"Agent '{name}' is already registered.")
        self._registry[name] = agent_cls

    def get(self, name: str) -> type[BaseAgent] | None:
        """Retrieve an agent class by name."""
        return self._registry.get(name)

    def list_agents(self) -> list[str]:
        """List the names of all registered agents."""
        return list(self._registry.keys())

    def clear(self) -> None:
        """Clear all registered agents."""
        self._registry.clear()


# Global registry singleton
agent_registry = AgentRegistry()


class AgentFactory:
    """Factory responsible for instantiating registered agents with dependencies."""

    def __init__(self, registry: AgentRegistry) -> None:
        self._registry = registry

    def create_agent(
        self,
        name: str,
        config_override: Any = None,
        **dependencies: Any,
    ) -> BaseAgent:
        """Instantiate an agent by name, overriding configuration and injecting dependencies."""
        agent_cls = self._registry.get(name)
        if not agent_cls:
            raise AgentRegistryError(f"Cannot create agent: '{name}' not found in registry.")

        try:
            # If the user passed config_override, we override the agent class defaults
            # Let's inspect class attributes or construct it
            # Typically: agent_cls has default metadata, capabilities, config
            # Let's support instantiating with default parameters or constructor injection

            # Extract standard parameters from the class or dependencies
            metadata = dependencies.get("metadata") or getattr(agent_cls, "DEFAULT_METADATA", None)
            capabilities = dependencies.get("capabilities") or getattr(
                agent_cls, "DEFAULT_CAPABILITIES", None
            )
            config = (
                config_override
                or dependencies.get("config")
                or getattr(agent_cls, "DEFAULT_CONFIG", None)
            )

            if not metadata or not capabilities or not config:
                # Fallback to instantiating with default empty/minimal values
                from app.agents.base import (
                    AgentCapabilities,
                    AgentConfiguration,
                    AgentMetadata,
                )

                metadata = metadata or AgentMetadata(name=name, description=f"Agent {name}")
                capabilities = capabilities or AgentCapabilities()
                config = config or AgentConfiguration()

            # Create agent instance
            # Inject remaining dependencies into constructor if needed
            exclude_keys = ("metadata", "capabilities", "config")
            extra_deps = {k: v for k, v in dependencies.items() if k not in exclude_keys}
            instance = agent_cls(
                metadata=metadata,
                capabilities=capabilities,
                config=config,
                **extra_deps,
            )
            return instance
        except Exception as e:
            raise AgentRegistryError(f"Failed to instantiate agent '{name}': {e}") from e


class AgentLoader:
    """Loader to resolve agent dependencies and configuration at runtime."""

    def __init__(self, factory: AgentFactory) -> None:
        self._factory = factory

    def load_agent(
        self,
        name: str,
        config_override: Any = None,
        **dependencies: Any,
    ) -> BaseAgent:
        """Resolve config and dependencies, then load the agent instance."""
        # This provides a clean extension hook for loading agents from DB or files
        return self._factory.create_agent(
            name=name,
            config_override=config_override,
            **dependencies,
        )
