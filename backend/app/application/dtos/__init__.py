"""Application Data Transfer Objects (DTOs).

DTOs carry data across layer boundaries. They are Pydantic models
and are the only type that crosses into the API layer.

Domain entities NEVER leave the application layer — only DTOs do.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AgentRunDTO(BaseModel):
    """DTO representing a single agent execution record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_name: str
    status: str
    duration_ms: int
    prompt_tokens: int
    completion_tokens: int
    error: str | None
    started_at: datetime
    completed_at: datetime | None


class TaskStatusDTO(BaseModel):
    """DTO representing a task's current status and progress."""

    model_config = ConfigDict(from_attributes=True)

    task_id: uuid.UUID
    status: str
    step_count: int
    query_preview: str
    current_agent: str | None = None
    agent_runs: list[AgentRunDTO] = Field(default_factory=list)
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


class SubmitTaskDTO(BaseModel):
    """DTO for incoming task submission request."""

    query: str = Field(
        min_length=10,
        max_length=4000,
        description="Research query - plain text, 10-4000 characters",
        examples=["Analyze the competitive landscape of enterprise AI platforms in 2026"],
    )
    options: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional execution parameters",
    )


class TaskCreatedDTO(BaseModel):
    """DTO returned after a task is created (202 Accepted)."""

    task_id: uuid.UUID
    status: str
    estimated_duration_seconds: int
    stream_url: str


class CitationDTO(BaseModel):
    """DTO for a single citation in the report."""

    url: str
    title: str
    retrieved_at: datetime
    snippet: str = ""
    domain: str = ""


class ReportDTO(BaseModel):
    """DTO for the full research report."""

    report_id: uuid.UUID
    task_id: uuid.UUID
    content: dict[str, Any]
    citations: list[CitationDTO]
    quality_score: float
    generated_at: datetime


class TaskListItemDTO(BaseModel):
    """Compact DTO for task list views."""

    task_id: uuid.UUID
    status: str
    query_preview: str
    step_count: int
    created_at: datetime
    completed_at: datetime | None
