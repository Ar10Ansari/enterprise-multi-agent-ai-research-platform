"""WorkflowEngine — top-level orchestrator for research workflows.

Responsibilities:
- Accept a user request and an ExecutionContext.
- Build and invoke the LangGraph compiled graph.
- Handle workflow-level timeout and cancellation.
- Emit WorkflowEvents for every lifecycle change.
- Save checkpoints after each step via the CheckpointManager.
- Return a structured WorkflowResult with the final state and metrics.
- Support interrupt/resume via checkpoint restoration.
"""

from __future__ import annotations

import asyncio
from typing import Any

from pydantic import BaseModel, Field

from app.config.logging import get_logger
from app.orchestration.context import ExecutionContext, ExecutionContextFactory, WorkflowConfig
from app.orchestration.errors import (
    HumanApprovalRequired,
    OrchestrationError,
    WorkflowCancelled,
    WorkflowTimeoutError,
)
from app.orchestration.events import WorkflowEvent, WorkflowEventType
from app.orchestration.graph import compile_research_graph
from app.orchestration.metrics import WorkflowMetrics
from app.orchestration.state import ResearchWorkflowState, WorkflowStatus

log = get_logger(__name__)


class WorkflowResult(BaseModel):
    """Structured result returned by WorkflowEngine.run()."""

    model_config = {"arbitrary_types_allowed": True}

    workflow_id: str
    task_id: str
    status: WorkflowStatus
    final_report: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = Field(default=None)
    metrics: dict[str, Any] = Field(default_factory=dict)
    timeline: dict[str, Any] = Field(default_factory=dict)
    state_snapshot: dict[str, Any] = Field(default_factory=dict)
    checkpoint_id: str | None = Field(default=None)
    human_approval_context: dict[str, Any] = Field(default_factory=dict)


class WorkflowEngineConfig(BaseModel):
    """Top-level engine configuration (wraps WorkflowConfig with engine-level flags)."""

    workflow_config: WorkflowConfig = Field(default_factory=WorkflowConfig)
    enable_checkpointing: bool = Field(default=True)
    enable_audit_log: bool = Field(default=True)


class WorkflowEngine:
    """Enterprise-grade workflow engine for the multi-agent research platform.

    The engine is the primary entry point for running workflows.  It:
    1. Creates an ExecutionContext (or reuses an injected one).
    2. Builds and compiles the LangGraph.
    3. Runs the graph with timeout protection.
    4. Handles HumanApprovalRequired by checkpointing and returning a paused result.
    5. Supports resume from a checkpoint.
    6. Emits structured WorkflowEvents and maintains an audit trail.
    """

    def __init__(
        self,
        factory: ExecutionContextFactory | None = None,
        engine_config: WorkflowEngineConfig | None = None,
    ) -> None:
        self._factory = factory or ExecutionContextFactory()
        self._engine_config = engine_config or WorkflowEngineConfig()
        self._active_runs: dict[str, asyncio.Task[Any]] = {}

    # ── Public API ────────────────────────────────────────────────────────────

    async def run(
        self,
        user_request: str,
        task_id: str = "",
        workflow_id: str = "",
        config_override: WorkflowConfig | None = None,
        extra: dict[str, Any] | None = None,
    ) -> WorkflowResult:
        """Execute a full research workflow for the given user request.

        Args:
            user_request: The natural language research query.
            task_id: Optional domain task ID for correlation.
            workflow_id: Optional workflow ID (auto-generated if empty).
            config_override: Per-run WorkflowConfig overrides.
            extra: Arbitrary key-value pairs forwarded to the ExecutionContext.

        Returns:
            WorkflowResult with status, report, metrics, and timeline.
        """
        exec_ctx = self._factory.create(
            task_id=task_id,
            workflow_id=workflow_id,
            config_override=config_override,
            extra=extra,
        )

        initial_state = ResearchWorkflowState(
            workflow_id=exec_ctx.workflow_id,
            task_id=exec_ctx.task_id,
            session_id=exec_ctx.workflow_id,
            status=WorkflowStatus.RUNNING,
            user_request=user_request,
        )

        return await self._execute(exec_ctx, initial_state)

    async def resume(
        self,
        workflow_id: str,
        approved: bool = True,
        checkpoint_id: str | None = None,
    ) -> WorkflowResult:
        """Resume a paused workflow from a checkpoint.

        Typically called after a human has reviewed and approved/rejected.

        Args:
            workflow_id: The workflow to resume.
            approved: Whether the human approved the workflow to continue.
            checkpoint_id: Specific checkpoint to restore (defaults to latest).
        """
        cp_manager = self._factory._checkpoint_manager

        if checkpoint_id:
            cp = await cp_manager.restore_by_id(checkpoint_id)
        else:
            cp = await cp_manager.restore(workflow_id)

        if not cp:
            raise OrchestrationError(f"No checkpoint found for workflow '{workflow_id}'.")

        exec_ctx = self._factory.create(
            task_id=cp.task_id,
            workflow_id=workflow_id,
        )

        # Reconstruct state from checkpoint and apply approval
        state_data = dict(cp.state_snapshot)
        state_data["human_approved"] = approved
        state_data["human_approval_pending"] = False
        state_data["status"] = WorkflowStatus.RUNNING

        restored_state = ResearchWorkflowState(**state_data)
        log.info(
            "workflow.resuming",
            workflow_id=workflow_id,
            checkpoint=cp.checkpoint_id,
            approved=approved,
        )
        return await self._execute(exec_ctx, restored_state)

    async def cancel(self, workflow_id: str) -> None:
        """Cancel an active workflow by its ID."""
        task = self._active_runs.get(workflow_id)
        if task and not task.done():
            task.cancel()
            log.info("workflow.cancel_requested", workflow_id=workflow_id)

    # ── Internal execution ────────────────────────────────────────────────────

    async def _execute(
        self,
        exec_ctx: ExecutionContext,
        initial_state: ResearchWorkflowState,
    ) -> WorkflowResult:
        """Core execution logic — build graph, run with timeout, handle results."""
        wid = exec_ctx.workflow_id
        tid = exec_ctx.task_id
        timeout = exec_ctx.config.workflow_timeout_seconds

        await self._emit(
            exec_ctx,
            WorkflowEventType.WORKFLOW_STARTED,
            payload={
                "user_request": initial_state.user_request,
            },
        )
        exec_ctx.timeline.record_workflow_start()

        try:
            graph = compile_research_graph(exec_ctx)

            async def _run_graph() -> ResearchWorkflowState:
                result = await graph.ainvoke(initial_state)
                # LangGraph returns a dict or state-like object
                if isinstance(result, dict):
                    return ResearchWorkflowState(**result)
                return result  # type: ignore[return-value]

            # Register as an active run so it can be cancelled
            loop = asyncio.get_event_loop()
            run_task = loop.create_task(_run_graph())
            self._active_runs[wid] = run_task

            try:
                final_state: ResearchWorkflowState = await asyncio.wait_for(
                    run_task, timeout=timeout
                )
            finally:
                self._active_runs.pop(wid, None)

        except TimeoutError as e:
            exec_ctx.timeline.record_workflow_end(success=False, error="Workflow timed out")
            exec_ctx.metrics.finalize("FAILED")
            await self._emit(
                exec_ctx, WorkflowEventType.WORKFLOW_FAILED, payload={"error": "timeout"}
            )
            raise WorkflowTimeoutError(f"Workflow '{wid}' timed out after {timeout}s.") from e

        except asyncio.CancelledError as e:
            exec_ctx.timeline.record_workflow_end(success=False, error="Workflow cancelled")
            exec_ctx.metrics.finalize("CANCELLED")
            await self._emit(exec_ctx, WorkflowEventType.WORKFLOW_CANCELLED)
            raise WorkflowCancelled(f"Workflow '{wid}' was cancelled.") from e

        except HumanApprovalRequired as e:
            # Checkpoint and return paused result
            state_snapshot = initial_state.model_dump(mode="json")
            cp = await exec_ctx.checkpoint_manager.save(
                workflow_id=wid,
                task_id=tid,
                node_name=e.node_name,
                state_snapshot=state_snapshot,
            )
            exec_ctx.timeline.record_checkpoint(cp.checkpoint_id)
            exec_ctx.timeline.record_workflow_end(success=False, error="awaiting_human_approval")
            exec_ctx.metrics.finalize("PAUSED")
            await self._emit(
                exec_ctx,
                WorkflowEventType.WORKFLOW_PAUSED,
                payload={"checkpoint_id": cp.checkpoint_id},
            )
            return WorkflowResult(
                workflow_id=wid,
                task_id=tid,
                status=WorkflowStatus.PAUSED,
                checkpoint_id=cp.checkpoint_id,
                human_approval_context=e.approval_context,
                metrics=self._metrics_dict(exec_ctx.metrics),
                timeline=exec_ctx.timeline.to_dict(),
            )

        except Exception as e:
            exec_ctx.timeline.record_workflow_end(success=False, error=str(e))
            exec_ctx.metrics.finalize("FAILED")
            await self._emit(exec_ctx, WorkflowEventType.WORKFLOW_FAILED, payload={"error": str(e)})
            raise

        # ── Success ───────────────────────────────────────────────────────────
        # Optionally checkpoint final state
        cp_id: str | None = None
        if self._engine_config.enable_checkpointing:
            state_snapshot = final_state.model_dump(mode="json")
            cp = await exec_ctx.checkpoint_manager.save(
                workflow_id=wid,
                task_id=tid,
                node_name="__final__",
                state_snapshot=state_snapshot,
            )
            cp_id = cp.checkpoint_id
            exec_ctx.timeline.record_checkpoint(cp_id)

        exec_ctx.timeline.record_workflow_end(success=True)
        exec_ctx.metrics.finalize("COMPLETED")
        await self._emit(
            exec_ctx, WorkflowEventType.WORKFLOW_COMPLETED, payload={"checkpoint_id": cp_id}
        )

        log.info(
            "workflow.completed",
            workflow_id=wid,
            task_id=tid,
            total_tokens=final_state.total_prompt_tokens + final_state.total_completion_tokens,
            nodes_completed=len(final_state.completed_nodes),
        )

        return WorkflowResult(
            workflow_id=wid,
            task_id=tid,
            status=WorkflowStatus.COMPLETED,
            final_report=final_state.final_report,
            metrics=self._metrics_dict(exec_ctx.metrics),
            timeline=exec_ctx.timeline.to_dict(),
            state_snapshot=final_state.model_dump(mode="json"),
            checkpoint_id=cp_id,
        )

    async def _emit(
        self,
        exec_ctx: ExecutionContext,
        event_type: WorkflowEventType,
        node_name: str = "",
        payload: dict[str, Any] | None = None,
    ) -> None:
        """Publish a WorkflowEvent (errors suppressed)."""
        event = WorkflowEvent(
            event_type=event_type,
            workflow_id=exec_ctx.workflow_id,
            task_id=exec_ctx.task_id,
            node_name=node_name,
            payload=payload or {},
        )
        await exec_ctx.event_bus.publish(event)

    @staticmethod
    def _metrics_dict(metrics: WorkflowMetrics) -> dict[str, Any]:
        return metrics.model_dump(mode="json")
