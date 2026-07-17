"""TaskOrchestrator — service to execute research tasks in the background."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from app.agents.providers import GeminiProvider, MockLLMProvider
from app.config import get_logger, settings
from app.domain.entities import AgentRun, Report
from app.domain.value_objects import Citation, TaskId, TokenUsage
from app.infrastructure.db.repositories.pg_report_repository import PgReportRepository
from app.infrastructure.db.repositories.pg_task_repository import PgTaskRepository
from app.infrastructure.db.session import db_session_context
from app.orchestration.context import ExecutionContextFactory
from app.orchestration.engine import WorkflowEngine
from app.orchestration.events import WorkflowEvent, WorkflowEventType, workflow_event_bus
from app.orchestration.state import WorkflowStatus

log = get_logger(__name__)


class TaskOrchestrator:
    """Manages background research task execution.

    1. Loads the task.
    2. Runs the WorkflowEngine with the task query.
    3. Handles success/failure state transitions.
    4. Records individual agent runs in the database.
    5. Saves the final report if the task finishes successfully.
    """

    def __init__(self) -> None:
        # Determine appropriate LLM Provider
        if settings.is_development and not settings.gemini_api_key:
            log.info("task_orchestrator.provider.mock", reason="No gemini_api_key in development")
            self.provider = MockLLMProvider()
        else:
            self.provider = GeminiProvider()

        self.factory = ExecutionContextFactory(provider=self.provider)
        self.engine = WorkflowEngine(factory=self.factory)

        # Register event subscriber for real-time WebSocket progress streaming
        workflow_event_bus.subscribe_all(self._on_workflow_event)
        log.info("task_orchestrator.initialized")

    async def run(self, task_id_str: str) -> None:
        """Run the research task in a background thread/task."""
        log.info("task_orchestrator.run.started", task_id=task_id_str)
        try:
            # 1. Fetch task and transition status to RUNNING
            async with db_session_context() as session:
                task_repo = PgTaskRepository(session)
                task_id = TaskId.from_string(task_id_str)
                task = await task_repo.get_by_id(task_id)
                if not task:
                    log.error("task_orchestrator.task_not_found", task_id=task_id_str)
                    return
                task.start()
                await task_repo.save(task)
                await session.commit()

            # 2. Execute graph
            result = await self.engine.run(
                user_request=str(task.query),
                task_id=task_id_str,
            )

            # 3. Save final results (agent runs, report, state) in a new session
            async with db_session_context() as session:
                task_repo = PgTaskRepository(session)
                report_repo = PgReportRepository(session)

                task = await task_repo.get_by_id(task_id)
                if not task:
                    log.error("task_orchestrator.task_not_found_final", task_id=task_id_str)
                    return

                # Record AgentRuns from timeline & metrics
                metrics_data = result.metrics or {}
                node_metrics = metrics_data.get("node_metrics", {})
                timeline_events = result.timeline.get("events", [])

                processed_nodes = set()
                for event in timeline_events:
                    event_type = event.get("event_type")
                    node_name = event.get("node_name")

                    if (
                        event_type in ("node_completed", "node_failed")
                        and node_name
                        and node_name not in processed_nodes
                    ):
                        processed_nodes.add(node_name)
                        agent_run = AgentRun.create(task_id=task.id, agent_name=node_name)

                        # Extract metrics for this run
                        m = node_metrics.get(node_name, {})
                        duration_ms = m.get("total_duration_ms", event.get("duration_ms") or 0)
                        prompt_tokens = m.get("total_prompt_tokens", 0)
                        completion_tokens = m.get("total_completion_tokens", 0)

                        token_usage = TokenUsage(
                            prompt_tokens=prompt_tokens,
                            completion_tokens=completion_tokens,
                            model=settings.llm_primary_model,
                        )

                        if event_type == "node_completed":
                            agent_run.complete(
                                output_snapshot={},
                                duration_ms=duration_ms,
                                token_usage=token_usage,
                            )
                        else:
                            agent_run.fail(error=event.get("error") or "Node failed execution")

                        task.record_agent_run(agent_run)

                # Set task graph if Planner was run
                if result.state_snapshot and "tasks" in result.state_snapshot:
                    task.set_task_graph(result.state_snapshot.get("tasks", []))

                # Handle final status transition
                if result.status == WorkflowStatus.COMPLETED:
                    final_report = result.final_report or {}
                    citations = [
                        Citation(
                            url=c.get("url", ""),
                            title=c.get("title", ""),
                            retrieved_at=datetime.now(UTC)
                            if not c.get("retrieved_at")
                            else datetime.fromisoformat(c["retrieved_at"]),
                            snippet=c.get("snippet", ""),
                            domain=c.get("domain", ""),
                        )
                        for c in final_report.get("citations", [])
                    ]

                    report = Report.create(
                        task_id=task.id,
                        content={
                            "summary": final_report.get("summary", ""),
                            "sections": final_report.get("sections", []),
                            "document": final_report.get("document", ""),
                            "markdown": final_report.get("markdown", ""),
                            "html": final_report.get("html", ""),
                            "metadata": final_report.get("metadata", {}),
                        },
                        citations=citations,
                        quality_score=final_report.get("metadata", {}).get("critic_score", 1.0),
                    )
                    await report_repo.save(report)
                    task.complete(report_id=report.id)

                elif result.status == WorkflowStatus.FAILED:
                    task.fail(reason=result.error_message or "Orchestration failed")
                elif result.status == WorkflowStatus.CANCELLED:
                    task.cancel()

                await task_repo.save(task)
                await session.commit()
                log.info("task_orchestrator.run.completed", task_id=task_id_str, status=task.status)

        except Exception as e:
            log.error("task_orchestrator.run.failed_uncaught", task_id=task_id_str, error=str(e))
            # Gracefully fail the task in DB if not already completed/failed
            try:
                async with db_session_context() as session:
                    task_repo = PgTaskRepository(session)
                    task_id = TaskId.from_string(task_id_str)
                    task = await task_repo.get_by_id(task_id)
                    if task and not task.status.is_terminal:
                        task.fail(reason=str(e))
                        await task_repo.save(task)
                        await session.commit()
            except Exception as db_err:
                log.error(
                    "task_orchestrator.cleanup_db_failed", task_id=task_id_str, error=str(db_err)
                )

    async def _on_workflow_event(self, event: WorkflowEvent) -> None:
        """Format and broadcast workflow events to Redis for WebSocket streaming."""
        ws_payload = None

        if event.event_type == WorkflowEventType.NODE_STARTED:
            ws_payload = {
                "event": "agent_started",
                "agent": event.node_name,
                "timestamp": event.timestamp.isoformat(),
            }
        elif event.event_type == WorkflowEventType.NODE_COMPLETED:
            ws_payload = {
                "event": "agent_completed",
                "agent": event.node_name,
                "duration_ms": event.payload.get("duration_ms", 0),
                "timestamp": event.timestamp.isoformat(),
            }
        elif event.event_type == WorkflowEventType.NODE_FAILED:
            ws_payload = {
                "event": "error",
                "agent": event.node_name,
                "message": event.payload.get("error", "Agent failed"),
                "timestamp": event.timestamp.isoformat(),
            }
        elif event.event_type == WorkflowEventType.WORKFLOW_COMPLETED:
            ws_payload = {
                "event": "report_ready",
                "task_id": event.task_id,
                "report_url": f"/api/v1/reports/{event.task_id}",
                "timestamp": event.timestamp.isoformat(),
            }
        elif event.event_type == WorkflowEventType.WORKFLOW_FAILED:
            ws_payload = {
                "event": "error",
                "message": event.payload.get("error", "Workflow failed"),
                "timestamp": event.timestamp.isoformat(),
            }
        elif event.event_type == WorkflowEventType.WORKFLOW_CANCELLED:
            ws_payload = {
                "event": "cancelled",
                "message": "Workflow was cancelled",
                "timestamp": event.timestamp.isoformat(),
            }
        else:
            ws_payload = {
                "event": "progress",
                "message": f"Event: {event.event_type} on node {event.node_name}"
                if event.node_name
                else f"Event: {event.event_type}",
                "timestamp": event.timestamp.isoformat(),
                "payload": event.payload,
            }

        if ws_payload:
            from app.infrastructure.cache.redis_client import publish_event, task_event_channel

            try:
                channel = await task_event_channel(event.task_id)
                await publish_event(channel, json.dumps(ws_payload))
            except Exception as e:
                log.warning("task_orchestrator.redis_publish_failed", error=str(e))


# Global singleton instance
task_orchestrator = TaskOrchestrator()
