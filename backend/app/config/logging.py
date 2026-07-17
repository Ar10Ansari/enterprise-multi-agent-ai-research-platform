"""Structured logging configuration using structlog.

Configures structlog with:
- JSON renderer in production
- Human-readable colored renderer in development
- Context-bound logger for request correlation
- Automatic redaction of sensitive fields
"""

from __future__ import annotations

import logging
import sys
from typing import TYPE_CHECKING, Any

import structlog

if TYPE_CHECKING:
    from structlog.types import EventDict, WrappedLogger

# Sensitive field names to redact in all log output
_SENSITIVE_FIELDS = frozenset(
    {
        "password",
        "secret",
        "secret_key",
        "api_key",
        "gemini_api_key",
        "tavily_api_key",
        "authorization",
        "token",
        "access_token",
        "refresh_token",
        "jwt",
    }
)


def _redact_sensitive(
    logger: WrappedLogger,
    method_name: str,
    event_dict: EventDict,
) -> EventDict:
    """Structlog processor: redact sensitive keys before output."""
    for key in list(event_dict.keys()):
        if key.lower() in _SENSITIVE_FIELDS:
            event_dict[key] = "***REDACTED***"
    return event_dict


def _add_log_level(
    logger: WrappedLogger,
    method_name: str,
    event_dict: EventDict,
) -> EventDict:
    """Add log level to event dict."""
    event_dict["level"] = method_name.upper()
    return event_dict


def configure_logging(
    log_level: str = "INFO",
    is_production: bool = False,
) -> None:
    """Configure structlog and stdlib logging.

    Call once at application startup (inside lifespan).

    Args:
        log_level: Logging level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        is_production: If True, renders JSON; otherwise colored console output.
    """
    level = getattr(logging, log_level.upper(), logging.INFO)

    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        _add_log_level,
        _redact_sensitive,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
    ]

    if is_production:
        # JSON output — parseable by ELK, Loki, CloudWatch
        processors = [
            *shared_processors,
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    else:
        # Human-readable colored console output for development
        processors = [
            *shared_processors,
            structlog.dev.ConsoleRenderer(colors=True),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )

    # Also configure stdlib logging to use structlog (for third-party libs)
    logging.basicConfig(
        format="%(message)s",
        level=level,
        stream=sys.stdout,
        force=True,
    )
    for name in ("uvicorn", "uvicorn.access", "sqlalchemy.engine"):
        logging.getLogger(name).setLevel(level)


def get_logger(name: str | None = None) -> Any:
    """Return a structlog logger bound to the given name.

    Usage:
        log = get_logger(__name__)
        log.info("something.happened", key="value")
    """
    return structlog.get_logger(name)
