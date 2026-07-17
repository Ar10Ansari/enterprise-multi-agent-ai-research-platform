"""Policies for agent execution retries, timeouts, and cancellation checks."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from app.agents.errors import AgentCancellationError, AgentTimeoutError

if TYPE_CHECKING:
    from app.agents.base import AgentExecutionContext, AgentState


class RetryPolicy(BaseModel):
    """Configuration for retry behavior when executing agent nodes."""

    max_retries: int = Field(default=3, ge=0)
    initial_delay: float = Field(default=1.0, ge=0.0)
    backoff_factor: float = Field(default=2.0, ge=1.0)
    max_delay: float = Field(default=10.0, ge=0.0)


async def apply_retry_policy(
    policy: RetryPolicy,
    func: Callable[[AgentState, AgentExecutionContext], Any],
    state: AgentState,
    exec_ctx: AgentExecutionContext,
) -> Any:
    """Execute the given function with exponential backoff retries.

    Checks constraints (timeouts, cancellations) between attempts.
    """
    retries = 0
    delay = policy.initial_delay

    while True:
        try:
            exec_ctx.check_constraints()
            if asyncio.iscoroutinefunction(func):
                return await func(state, exec_ctx)
            else:
                return func(state, exec_ctx)
        except (AgentTimeoutError, AgentCancellationError):
            # Do not retry cancellation or timeout errors
            raise
        except Exception as e:
            retries += 1
            if retries > policy.max_retries:
                raise e

            # Wait with backoff, checking cancellation periodically
            wait_remaining = min(delay, policy.max_delay)
            delay *= policy.backoff_factor

            # Break sleep into 100ms chunks to react quickly to cancellation/timeouts
            chunk_size = 0.1
            while wait_remaining > 0:
                exec_ctx.check_constraints()
                sleep_time = min(chunk_size, wait_remaining)
                await asyncio.sleep(sleep_time)
                wait_remaining -= sleep_time

            exec_ctx.check_constraints()
