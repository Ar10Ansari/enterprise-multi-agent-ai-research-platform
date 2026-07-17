"""Unit tests for domain value objects."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest

from app.domain.value_objects import (
    Citation,
    ResearchQuery,
    TaskId,
    TokenUsage,
)

# ── TaskId ────────────────────────────────────────────────────────────────────


class TestTaskId:
    def test_generate_creates_unique_ids(self):
        id1 = TaskId.generate()
        id2 = TaskId.generate()
        assert id1 != id2

    def test_from_string_valid_uuid(self):
        raw = "550e8400-e29b-41d4-a716-446655440000"
        task_id = TaskId.from_string(raw)
        assert str(task_id) == raw

    def test_from_string_invalid_raises(self):
        with pytest.raises(ValueError, match="Invalid TaskId"):
            TaskId.from_string("not-a-uuid")

    def test_equality_by_value(self):
        uid = uuid.uuid4()
        assert TaskId(value=uid) == TaskId(value=uid)

    def test_str_returns_uuid_string(self):
        uid = uuid.uuid4()
        task_id = TaskId(value=uid)
        assert str(task_id) == str(uid)

    def test_as_uuid_returns_uuid(self):
        uid = uuid.uuid4()
        task_id = TaskId(value=uid)
        assert task_id.as_uuid() == uid


# ── ResearchQuery ─────────────────────────────────────────────────────────────


class TestResearchQuery:
    def test_create_valid_query(self):
        query = ResearchQuery.create("What are the best practices for LangGraph?")
        assert len(query) > 0

    def test_create_strips_whitespace(self):
        query = ResearchQuery.create("  What is LangGraph?  " + " " * 50)
        assert not query.value.startswith(" ")
        assert not query.value.endswith(" ")

    def test_create_strips_html(self):
        query = ResearchQuery.create("<script>alert('xss')</script>What is LangGraph?")
        assert "<script>" not in query.value

    def test_too_short_raises(self):
        with pytest.raises(ValueError, match="too short"):
            ResearchQuery.create("Short")

    def test_too_long_raises(self):
        with pytest.raises(ValueError, match="too long"):
            ResearchQuery.create("x" * 4001)

    def test_exactly_min_length_succeeds(self):
        query = ResearchQuery.create("a" * 10)
        assert len(query) == 10

    def test_null_bytes_removed(self):
        query = ResearchQuery.create("What is LangGraph?\x00 Answer me.")
        assert "\x00" not in query.value

    def test_str_returns_value(self):
        raw = "What is the future of multi-agent systems?"
        query = ResearchQuery.create(raw)
        assert str(query) == raw

    def test_immutability(self):
        query = ResearchQuery.create("What is multi-agent AI research?")
        with pytest.raises(AttributeError):  # frozen dataclass
            query.value = "changed"  # type: ignore[misc]


# ── Citation ──────────────────────────────────────────────────────────────────


class TestCitation:
    def test_create_valid_citation(self):
        c = Citation.create(
            url="https://example.com/article",
            title="Example Article",
        )
        assert c.domain == "example.com"
        assert c.retrieved_at is not None

    def test_empty_url_raises(self):
        with pytest.raises(ValueError, match="URL must not be empty"):
            Citation(
                url="",
                title="Title",
                retrieved_at=datetime.now(tz=UTC),
            )

    def test_non_http_url_raises(self):
        with pytest.raises(ValueError, match="http or https"):
            Citation(
                url="ftp://example.com",
                title="Title",
                retrieved_at=datetime.now(tz=UTC),
            )

    def test_empty_title_raises(self):
        with pytest.raises(ValueError, match="title must not be empty"):
            Citation(
                url="https://example.com",
                title="  ",
                retrieved_at=datetime.now(tz=UTC),
            )

    def test_to_dict_contains_required_keys(self):
        c = Citation.create(url="https://example.com", title="Test")
        d = c.to_dict()
        assert {"url", "title", "retrieved_at", "snippet", "domain"} == set(d.keys())


# ── TokenUsage ────────────────────────────────────────────────────────────────


class TestTokenUsage:
    def test_total_tokens(self):
        usage = TokenUsage(prompt_tokens=100, completion_tokens=50)
        assert usage.total_tokens == 150

    def test_zero_factory(self):
        usage = TokenUsage.zero(model="test-model")
        assert usage.prompt_tokens == 0
        assert usage.completion_tokens == 0
        assert usage.total_tokens == 0

    def test_negative_tokens_raise(self):
        with pytest.raises(ValueError, match="non-negative"):
            TokenUsage(prompt_tokens=-1, completion_tokens=0)

    def test_addition(self):
        u1 = TokenUsage(prompt_tokens=100, completion_tokens=50, model="gpt-4")
        u2 = TokenUsage(prompt_tokens=200, completion_tokens=75, model="gpt-4")
        combined = u1 + u2
        assert combined.prompt_tokens == 300
        assert combined.completion_tokens == 125
        assert combined.total_tokens == 425
