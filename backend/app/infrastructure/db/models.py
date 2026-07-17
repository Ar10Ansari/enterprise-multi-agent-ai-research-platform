"""SQLAlchemy ORM models — infrastructure layer only.

These models are separate from domain entities.
Mapping between ORM models and domain entities happens in repositories.

Design decisions:
- Use mapped_column() / Mapped[] (SQLAlchemy 2.0 style)
- All timestamps are timezone-aware (TIMESTAMPTZ)
- UUIDs are stored as native UUID type
- JSONB for flexible schema fields
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    UUID,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    """Base class for all ORM models."""


# ── ResearchTask ──────────────────────────────────────────────────────────────


class ResearchTaskModel(Base):
    __tablename__ = "research_tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    query: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING", index=True)
    task_graph: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    step_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    agent_runs: Mapped[list[AgentRunModel]] = relationship(
        "AgentRunModel",
        back_populates="task",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    report: Mapped[ReportModel | None] = relationship(
        "ReportModel",
        back_populates="task",
        cascade="all, delete-orphan",
        uselist=False,
        lazy="selectin",
    )

    __table_args__ = (Index("ix_research_tasks_status_created", "status", "created_at"),)


# ── AgentRun ──────────────────────────────────────────────────────────────────


class AgentRunModel(Base):
    __tablename__ = "agent_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("research_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_name: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="RUNNING")

    input_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    output_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    task: Mapped[ResearchTaskModel] = relationship("ResearchTaskModel", back_populates="agent_runs")

    __table_args__ = (Index("ix_agent_runs_task_agent", "task_id", "agent_name"),)


# ── Report ────────────────────────────────────────────────────────────────────


class ReportModel(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("research_tasks.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,  # One report per task
    )
    content: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    citations: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # Relationships
    task: Mapped[ResearchTaskModel] = relationship("ResearchTaskModel", back_populates="report")

    __table_args__ = (UniqueConstraint("task_id", name="uq_reports_task_id"),)


# ── DocumentChunk (for vector memory) ────────────────────────────────────────


class DocumentChunkModel(Base):
    """Vector memory store for retrieved research content.

    The embedding column uses pgvector. The vector dimension (768)
    matches all-MiniLM-L6-v2 / paraphrase-multilingual-MiniLM-L12-v2.
    """

    __tablename__ = "document_chunks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("research_tasks.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # Note: pgvector column added via Alembic migration (requires extension)
    # embedding: Vector(768) -- handled in migration, not here to avoid import dep
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    chunk_type: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSON, nullable=False, default=dict
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (Index("ix_document_chunks_task_chunk_type", "task_id", "chunk_type"),)
