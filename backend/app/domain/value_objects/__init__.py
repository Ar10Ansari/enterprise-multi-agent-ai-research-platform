"""Domain value objects — immutable, self-validating types.

Value objects enforce their own invariants at construction time.
They are equal by value, not identity.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

import bleach

# ── TaskId ───────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class TaskId:
    """Typed UUID wrapper for ResearchTask identity."""

    value: uuid.UUID

    def __str__(self) -> str:
        return str(self.value)

    def __repr__(self) -> str:
        return f"TaskId({self.value})"

    @classmethod
    def generate(cls) -> TaskId:
        """Generate a new random TaskId."""
        return cls(value=uuid.uuid4())

    @classmethod
    def from_string(cls, raw: str) -> TaskId:
        """Parse a UUID string. Raises ValueError if invalid."""
        try:
            return cls(value=uuid.UUID(raw))
        except (ValueError, AttributeError) as exc:
            raise ValueError(f"Invalid TaskId: {raw!r}") from exc

    def as_uuid(self) -> uuid.UUID:
        return self.value


# ── ReportId ─────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class ReportId:
    """Typed UUID wrapper for Report identity."""

    value: uuid.UUID

    def __str__(self) -> str:
        return str(self.value)

    @classmethod
    def generate(cls) -> ReportId:
        return cls(value=uuid.uuid4())

    @classmethod
    def from_string(cls, raw: str) -> ReportId:
        try:
            return cls(value=uuid.UUID(raw))
        except (ValueError, AttributeError) as exc:
            raise ValueError(f"Invalid ReportId: {raw!r}") from exc


# ── AgentRunId ───────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class AgentRunId:
    """Typed UUID wrapper for AgentRun identity."""

    value: uuid.UUID

    def __str__(self) -> str:
        return str(self.value)

    @classmethod
    def generate(cls) -> AgentRunId:
        return cls(value=uuid.uuid4())


# ── ResearchQuery ─────────────────────────────────────────────────────────────

_MIN_QUERY_LEN = 10
_MAX_QUERY_LEN = 4000
# Characters that could enable prompt injection if passed raw to LLM templates
_DISALLOWED_PATTERN = re.compile(r"[<>{}\[\]\\]")


@dataclass(frozen=True)
class ResearchQuery:
    """Validated, sanitized research query.

    Invariants:
    - Length between 10 and 4000 characters (after stripping)
    - HTML tags stripped (bleach)
    - Null bytes removed
    """

    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise TypeError("ResearchQuery value must be a string")
        if len(self.value) < _MIN_QUERY_LEN:
            raise ValueError(f"Query too short: minimum {_MIN_QUERY_LEN} characters required")
        if len(self.value) > _MAX_QUERY_LEN:
            raise ValueError(f"Query too long: maximum {_MAX_QUERY_LEN} characters allowed")

    @classmethod
    def create(cls, raw: str) -> ResearchQuery:
        """Create a ResearchQuery from raw user input.

        Strips whitespace, removes HTML tags and null bytes.
        Raises ValueError if the result fails invariants.
        """
        # Strip HTML tags
        sanitized = bleach.clean(raw.strip(), tags=[], strip=True)
        # Remove null bytes
        sanitized = sanitized.replace("\x00", "")
        return cls(value=sanitized)

    def __len__(self) -> int:
        return len(self.value)

    def __str__(self) -> str:
        return self.value


# ── Citation ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Citation:
    """Immutable source reference with provenance metadata.

    Invariants:
    - URL must be a valid http/https URL
    - Title must be non-empty
    - retrieved_at must be present
    """

    url: str
    title: str
    retrieved_at: datetime
    snippet: str = ""
    domain: str = ""

    def __post_init__(self) -> None:
        if not self.url:
            raise ValueError("Citation URL must not be empty")
        parsed = urlparse(self.url)
        if parsed.scheme not in ("http", "https"):
            raise ValueError(f"Citation URL must be http or https: {self.url!r}")
        if not self.title.strip():
            raise ValueError("Citation title must not be empty")

    @classmethod
    def create(
        cls,
        url: str,
        title: str,
        snippet: str = "",
    ) -> Citation:
        """Create a Citation with auto-derived domain and current timestamp."""
        parsed = urlparse(url)
        return cls(
            url=url,
            title=title.strip(),
            retrieved_at=datetime.now(tz=UTC),
            snippet=snippet,
            domain=parsed.netloc,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "title": self.title,
            "retrieved_at": self.retrieved_at.isoformat(),
            "snippet": self.snippet,
            "domain": self.domain,
        }


# ── TokenUsage ────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class TokenUsage:
    """Token consumption for a single LLM call.

    Invariants:
    - All counts must be non-negative
    """

    prompt_tokens: int
    completion_tokens: int
    model: str = ""

    def __post_init__(self) -> None:
        if self.prompt_tokens < 0:
            raise ValueError("prompt_tokens must be non-negative")
        if self.completion_tokens < 0:
            raise ValueError("completion_tokens must be non-negative")

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    @classmethod
    def zero(cls, model: str = "") -> TokenUsage:
        return cls(prompt_tokens=0, completion_tokens=0, model=model)

    def __add__(self, other: TokenUsage) -> TokenUsage:
        return TokenUsage(
            prompt_tokens=self.prompt_tokens + other.prompt_tokens,
            completion_tokens=self.completion_tokens + other.completion_tokens,
            model=self.model or other.model,
        )
