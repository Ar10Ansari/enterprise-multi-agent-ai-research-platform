"""Unit tests for ResearchTask domain entity."""

from __future__ import annotations

import pytest

from app.domain.entities import AgentRun, AgentRunStatus, ResearchTask, TaskStatus
from app.domain.events import TaskCompleted, TaskCreated, TaskFailed, TaskStarted
from app.domain.value_objects import ReportId, ResearchQuery, TokenUsage


@pytest.fixture
def task() -> ResearchTask:
    query = ResearchQuery.create("Analyze the competitive landscape of enterprise AI in 2026")
    return ResearchTask.create(query=query)


class TestResearchTaskCreation:
    def test_create_generates_unique_id(self):
        q = ResearchQuery.create("What is the future of AI research platforms?")
        t1 = ResearchTask.create(query=q)
        t2 = ResearchTask.create(query=q)
        assert t1.id != t2.id

    def test_initial_status_is_pending(self, task: ResearchTask):
        assert task.status == TaskStatus.PENDING

    def test_create_emits_task_created_event(self, task: ResearchTask):
        events = task.collect_events()
        assert len(events) == 1
        assert isinstance(events[0], TaskCreated)
        assert events[0].task_id == str(task.id)

    def test_collect_events_clears_queue(self, task: ResearchTask):
        task.collect_events()  # First call
        events = task.collect_events()  # Second call
        assert events == []


class TestTaskStateMachine:
    def test_start_transitions_to_running(self, task: ResearchTask):
        task.collect_events()  # clear creation event
        task.start()
        assert task.status == TaskStatus.RUNNING

    def test_start_emits_task_started(self, task: ResearchTask):
        task.collect_events()
        task.start()
        events = task.collect_events()
        assert any(isinstance(e, TaskStarted) for e in events)

    def test_start_sets_started_at(self, task: ResearchTask):
        task.start()
        assert task.started_at is not None

    def test_cannot_start_twice(self, task: ResearchTask):
        task.start()
        with pytest.raises(ValueError, match="Must be PENDING"):
            task.start()

    def test_complete_transitions_to_completed(self, task: ResearchTask):
        task.start()
        task.collect_events()
        report_id = ReportId.generate()
        task.complete(report_id)
        assert task.status == TaskStatus.COMPLETED

    def test_complete_emits_task_completed(self, task: ResearchTask):
        task.start()
        task.collect_events()
        report_id = ReportId.generate()
        task.complete(report_id)
        events = task.collect_events()
        assert any(isinstance(e, TaskCompleted) for e in events)

    def test_cannot_complete_pending_task(self, task: ResearchTask):
        with pytest.raises(ValueError, match="Must be RUNNING"):
            task.complete(ReportId.generate())

    def test_fail_transitions_to_failed(self, task: ResearchTask):
        task.start()
        task.fail("LLM API timeout")
        assert task.status == TaskStatus.FAILED

    def test_fail_emits_task_failed(self, task: ResearchTask):
        task.start()
        task.collect_events()
        task.fail("step limit reached")
        events = task.collect_events()
        assert any(isinstance(e, TaskFailed) for e in events)

    def test_fail_stores_error_message(self, task: ResearchTask):
        task.start()
        task.fail("network error")
        assert task.error_message == "network error"

    def test_cannot_fail_completed_task(self, task: ResearchTask):
        task.start()
        task.complete(ReportId.generate())
        with pytest.raises(ValueError, match="terminal status"):
            task.fail("too late")

    def test_cancel_from_pending(self, task: ResearchTask):
        task.cancel()
        assert task.status == TaskStatus.CANCELLED

    def test_cancel_from_running(self, task: ResearchTask):
        task.start()
        task.cancel()
        assert task.status == TaskStatus.CANCELLED

    def test_cannot_cancel_completed(self, task: ResearchTask):
        task.start()
        task.complete(ReportId.generate())
        with pytest.raises(ValueError, match="terminal status"):
            task.cancel()


class TestAgentRunRecording:
    def test_record_agent_run_increments_step_count(self, task: ResearchTask):
        task.start()
        task.collect_events()
        run = AgentRun.create(task.id, "planner")
        run.complete(output_snapshot={}, duration_ms=1000)
        task.record_agent_run(run)
        assert task.step_count == 1

    def test_record_failed_agent_run(self, task: ResearchTask):
        task.start()
        task.collect_events()
        run = AgentRun.create(task.id, "retriever")
        run.fail("network error")
        task.record_agent_run(run)
        assert task.step_count == 1
        assert task.agent_runs[0].status == AgentRunStatus.FAILED

    def test_agent_run_complete_sets_token_usage(self):
        query = ResearchQuery.create("Test query for agent run token usage")
        task = ResearchTask.create(query=query)
        task.start()
        run = AgentRun.create(task.id, "planner")
        usage = TokenUsage(prompt_tokens=500, completion_tokens=200, model="gemini")
        run.complete(output_snapshot={"result": "done"}, duration_ms=2100, token_usage=usage)
        assert run.token_usage.prompt_tokens == 500
        assert run.token_usage.total_tokens == 700
