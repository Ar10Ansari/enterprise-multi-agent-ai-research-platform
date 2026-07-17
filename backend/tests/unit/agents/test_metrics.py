from unittest.mock import MagicMock, patch

from app.agents.metrics import AgentLogger, AgentMetricsCollector


def test_metrics_collector() -> None:
    collector = AgentMetricsCollector()

    # Record first success
    collector.record_execution(
        agent_name="agent-1",
        duration_ms=100,
        prompt_tokens=10,
        completion_tokens=5,
        success=True,
    )

    # Record second success
    collector.record_execution(
        agent_name="agent-1",
        duration_ms=150,
        prompt_tokens=20,
        completion_tokens=10,
        success=True,
    )

    # Record failure
    collector.record_execution(
        agent_name="agent-1",
        duration_ms=50,
        prompt_tokens=5,
        completion_tokens=0,
        success=False,
    )

    metrics = collector.get_metrics_for_agent("agent-1")

    assert metrics.call_count == 3
    assert metrics.success_count == 2
    assert metrics.failure_count == 1
    assert metrics.total_duration_ms == 300
    assert metrics.average_duration_ms == 100.0
    assert metrics.total_prompt_tokens == 35
    assert metrics.total_completion_tokens == 15
    assert metrics.total_tokens == 50


@patch("app.agents.metrics.get_logger")
def test_agent_logger_binds_and_logs(mock_get_logger) -> None:
    mock_logger = MagicMock()
    mock_get_logger.return_value.bind.return_value = mock_logger

    agent_logger = AgentLogger("test_agent")

    mock_get_logger.return_value.bind.assert_called_once_with(agent="test_agent")

    # Test log_start
    agent_logger.log_start(task_id="task-123", step_count=2, input_keys=["query"])
    mock_logger.info.assert_called_with(
        "agent.started",
        task_id="task-123",
        step=2,
        input_keys=["query"],
    )

    # Test log_success
    agent_logger.log_success(task_id="task-123", duration_ms=120, output_keys=["result"])
    mock_logger.info.assert_called_with(
        "agent.success",
        task_id="task-123",
        duration_ms=120,
        output_keys=["result"],
    )

    # Test log_failure
    agent_logger.log_failure(task_id="task-123", error="Unexpected error", duration_ms=250)
    mock_logger.error.assert_called_with(
        "agent.failed",
        task_id="task-123",
        duration_ms=250,
        error="Unexpected error",
    )

    # Clear metrics collector for cleanliness
    from app.agents.metrics import metrics_collector

    metrics_collector.clear()
