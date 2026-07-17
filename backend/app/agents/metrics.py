"""Agent logging and performance metrics tracking."""

from __future__ import annotations

from collections import defaultdict

from pydantic import BaseModel, Field

from app.config.logging import get_logger

log = get_logger(__name__)


class AgentPerformanceMetrics(BaseModel):
    """Execution performance metrics for a single agent."""

    agent_name: str
    call_count: int = Field(default=0, ge=0)
    success_count: int = Field(default=0, ge=0)
    failure_count: int = Field(default=0, ge=0)
    total_duration_ms: int = Field(default=0, ge=0)
    total_prompt_tokens: int = Field(default=0, ge=0)
    total_completion_tokens: int = Field(default=0, ge=0)

    @property
    def average_duration_ms(self) -> float:
        """Calculate average execution time in milliseconds."""
        if self.call_count == 0:
            return 0.0
        return self.total_duration_ms / self.call_count

    @property
    def total_tokens(self) -> int:
        """Get the sum of all prompt and completion tokens."""
        return self.total_prompt_tokens + self.total_completion_tokens


class AgentMetricsCollector:
    """Central registry tracking performance and token metrics across all agents."""

    def __init__(self) -> None:
        self._metrics: dict[str, AgentPerformanceMetrics] = defaultdict(
            lambda: AgentPerformanceMetrics(agent_name="unknown")
        )

    def record_execution(
        self,
        agent_name: str,
        duration_ms: int,
        prompt_tokens: int,
        completion_tokens: int,
        success: bool,
    ) -> None:
        """Record the outcomes and resource consumption of an agent run."""
        metrics = self._metrics[agent_name]
        metrics.agent_name = agent_name
        metrics.call_count += 1
        if success:
            metrics.success_count += 1
        else:
            metrics.failure_count += 1
        metrics.total_duration_ms += duration_ms
        metrics.total_prompt_tokens += prompt_tokens
        metrics.total_completion_tokens += completion_tokens

        # Structured log entry for observability (consumed by dashboard/ELK/Loki)
        log.info(
            "agent.execution.metrics",
            agent_name=agent_name,
            duration_ms=duration_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            success=success,
        )

    def get_metrics_for_agent(self, agent_name: str) -> AgentPerformanceMetrics:
        """Get performance metrics for a specific agent."""
        return self._metrics[agent_name]

    def get_all_metrics(self) -> dict[str, AgentPerformanceMetrics]:
        """Get all recorded agent performance metrics."""
        return dict(self._metrics)

    def clear(self) -> None:
        """Clear all metrics from collector."""
        self._metrics.clear()


# Global metrics collector instance
metrics_collector = AgentMetricsCollector()


class AgentLogger:
    """Helper class providing structured logging bound to execution context details."""

    def __init__(self, agent_name: str) -> None:
        self._logger = get_logger(agent_name).bind(agent=agent_name)

    def log_start(self, task_id: str, step_count: int, input_keys: list[str]) -> None:
        """Log agent start with binding task information."""
        self._logger.info(
            "agent.started",
            task_id=task_id,
            step=step_count,
            input_keys=input_keys,
        )

    def log_success(self, task_id: str, duration_ms: int, output_keys: list[str]) -> None:
        """Log agent success with execution duration and outputs."""
        self._logger.info(
            "agent.success",
            task_id=task_id,
            duration_ms=duration_ms,
            output_keys=output_keys,
        )

    def log_failure(self, task_id: str, error: str, duration_ms: int) -> None:
        """Log agent failure with exception details."""
        self._logger.error(
            "agent.failed",
            task_id=task_id,
            duration_ms=duration_ms,
            error=error,
        )
