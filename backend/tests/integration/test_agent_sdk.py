import pytest
from pydantic import BaseModel, Field

from app.agents import (
    AgentCapabilities,
    AgentConfiguration,
    AgentContext,
    AgentMetadata,
    AgentState,
    BaseAgent,
    BaseLLMProvider,
    BaseTool,
    LLMMessage,
    MockLLMProvider,
    PromptRegistry,
    PromptTemplate,
    ToolExecutor,
    ToolRegistry,
    event_bus,
    metrics_collector,
)


# 1. Define integration test tool
class MultiplyArgs(BaseModel):
    a: int = Field(description="First integer")
    b: int = Field(description="Second integer")


class MultiplyTool(BaseTool):
    name = "multiply"
    description = "Multiply two integers together"
    args_schema = MultiplyArgs

    async def _execute(self, a: int, b: int) -> int:
        return a * b


# 2. Define integration test agent
class ResearchOrchestratorAgent(BaseAgent):
    """An agent that coordinates prompts, tools, and provider queries."""

    def __init__(
        self,
        metadata: AgentMetadata,
        capabilities: AgentCapabilities,
        config: AgentConfiguration,
        provider: BaseLLMProvider,
        tool_executor: ToolExecutor,
        prompt_registry: PromptRegistry,
    ) -> None:
        super().__init__(metadata, capabilities, config)
        self.provider = provider
        self.tool_executor = tool_executor
        self.prompt_registry = prompt_registry

    async def _execute(self, state: AgentState, exec_ctx: dict) -> dict:
        # Enforce execution context constraints
        exec_ctx.check_constraints()

        # Step A: Render the system instruction prompt
        system_prompt = self.prompt_registry.render_prompt(
            "system_instruction",
            role_description=self.metadata.description,
        )

        # Step B: Render user instruction prompt
        user_prompt = self.prompt_registry.render_prompt(
            "user_request",
            topic=state.get("topic"),
        )

        # Step C: Mock tool call execution
        # Perform MultiplyTool calculation safely
        tool_result = await self.tool_executor.execute(
            tool_name="multiply",
            args={"a": 6, "b": 7},
            agent_capabilities=self.capabilities,
            exec_ctx=exec_ctx,
        )

        # Step D: Construct LLM Messages and call provider
        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=f"{user_prompt}. Tool result is {tool_result.data}"),
        ]

        llm_response = await self.provider.generate(
            messages=messages,
            model_name=self.config.model_name,
            temperature=self.config.temperature,
        )

        return {
            "prompt_rendered": user_prompt,
            "calculation_result": tool_result.data,
            "llm_output": llm_response.content,
            "prompt_tokens": llm_response.prompt_tokens,
            "completion_tokens": llm_response.completion_tokens,
        }


@pytest.mark.asyncio
async def test_agent_sdk_integration_orchestration() -> None:
    # Clear registries for clean test run
    metrics_collector.clear()

    # 1. Setup Prompt Registry
    prompts = PromptRegistry()
    prompts.register(
        PromptTemplate(
            name="system_instruction",
            template="You are an expert. {role_description}.",
            required_variables=["role_description"],
        )
    )
    prompts.register(
        PromptTemplate(
            name="user_request",
            template="Investigate the topic: {topic}",
            required_variables=["topic"],
        )
    )

    # 2. Setup Tool Registry
    tools = ToolRegistry()
    multiply_tool = MultiplyTool()
    tools.register(multiply_tool)
    tool_executor = ToolExecutor(tools)

    # 3. Setup LLM Provider
    provider = MockLLMProvider(default_response="Integration test report output")

    # 4. Setup metadata, capabilities, config
    metadata = AgentMetadata(
        name="research_orchestrator",
        description="Coordinates research task workflows",
    )
    capabilities = AgentCapabilities(allowed_tools=["multiply"])
    config = AgentConfiguration(model_name="gemini/gemini-2.5-flash")

    # 5. Instantiate Agent
    agent = ResearchOrchestratorAgent(
        metadata=metadata,
        capabilities=capabilities,
        config=config,
        provider=provider,
        tool_executor=tool_executor,
        prompt_registry=prompts,
    )

    # 6. Subscribe to event bus to monitor events
    events = []

    async def log_events(event):
        events.append(event)

    event_bus.subscribe_all(log_events)

    # 7. Run Agent execution pipeline
    state = AgentState(data={"topic": "Quantum Computing"})
    context = AgentContext(task_id="integration-task-001")

    result = await agent.run(state, context)

    # Clean subscription
    event_bus.unsubscribe_all(log_events)

    # 8. Assertions
    assert result.status == "SUCCESS"
    assert result.data["calculation_result"] == 42
    assert result.data["llm_output"] == "Integration test report output"
    assert "Quantum Computing" in result.data["prompt_rendered"]

    # Verify event logs
    tool_started = next((e for e in events if e.event_type == "tool_started"), None)
    tool_completed = next((e for e in events if e.event_type == "tool_completed"), None)
    assert tool_started is not None
    assert tool_completed is not None

    # Verify metrics collector
    metrics = metrics_collector.get_metrics_for_agent("research_orchestrator")
    assert metrics.call_count == 1
    assert metrics.success_count == 1
    assert metrics.total_prompt_tokens == 10
