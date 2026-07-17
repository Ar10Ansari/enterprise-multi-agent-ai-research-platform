"""Centralised exception hierarchy and FastAPI exception handlers.

Design:
- DomainError: base for all domain-layer exceptions
- ApplicationError: base for use-case layer exceptions
- APIError: base for HTTP-level exceptions (404, 409, etc.)
- All errors map to structured JSON responses with correlation_id
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.responses import ORJSONResponse

# ── Domain exceptions ─────────────────────────────────────────────────────────


class DomainError(Exception):
    """Base class for domain-layer business rule violations."""


class InvalidQueryError(DomainError):
    """Raised when a ResearchQuery fails invariant validation."""


class InvalidStateTransitionError(DomainError):
    """Raised when a state transition is not allowed by the state machine."""


# ── Application exceptions ────────────────────────────────────────────────────


class ApplicationError(Exception):
    """Base class for application-layer errors."""


class TaskNotFoundError(ApplicationError):
    """Raised when a task cannot be found by ID."""

    def __init__(self, task_id: str) -> None:
        super().__init__(f"Task not found: {task_id}")
        self.task_id = task_id


class ReportNotFoundError(ApplicationError):
    """Raised when a report is not yet available for a task."""

    def __init__(self, task_id: str) -> None:
        super().__init__(f"Report not found for task: {task_id}")
        self.task_id = task_id


class TaskAlreadyRunningError(ApplicationError):
    """Raised when attempting to start an already-running task."""


# ── API / HTTP exceptions ─────────────────────────────────────────────────────


class APIError(Exception):
    """Base class for HTTP-level errors returned as structured JSON."""

    def __init__(
        self,
        status_code: int,
        message: str,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.error_code = error_code or f"HTTP_{status_code}"
        self.details = details or {}


class NotFoundError(APIError):
    def __init__(self, resource: str, resource_id: str) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            message=f"{resource} not found: {resource_id}",
            error_code="NOT_FOUND",
        )


class UnauthorizedError(APIError):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            message=message,
            error_code="UNAUTHORIZED",
        )


class ForbiddenError(APIError):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            message=message,
            error_code="FORBIDDEN",
        )


class RateLimitExceededError(APIError):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            message="Rate limit exceeded. Please retry after a moment.",
            error_code="RATE_LIMIT_EXCEEDED",
        )


class ConflictError(APIError):
    def __init__(self, message: str) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            message=message,
            error_code="CONFLICT",
        )


# ── Error response schema ─────────────────────────────────────────────────────


def _error_response(
    status_code: int,
    error_code: str,
    message: str,
    correlation_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> ORJSONResponse:
    return ORJSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": error_code,
                "message": message,
                "details": details or {},
            },
            "correlation_id": correlation_id,
        },
    )


# ── FastAPI exception handlers ────────────────────────────────────────────────


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers on the FastAPI app."""

    @app.exception_handler(APIError)
    async def api_error_handler(request: Request, exc: APIError) -> ORJSONResponse:
        correlation_id = getattr(request.state, "correlation_id", None)
        return _error_response(
            status_code=exc.status_code,
            error_code=exc.error_code,
            message=exc.message,
            correlation_id=correlation_id,
            details=exc.details,
        )

    @app.exception_handler(TaskNotFoundError)
    async def task_not_found_handler(request: Request, exc: TaskNotFoundError) -> ORJSONResponse:
        correlation_id = getattr(request.state, "correlation_id", None)
        return _error_response(
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="TASK_NOT_FOUND",
            message=str(exc),
            correlation_id=correlation_id,
        )

    @app.exception_handler(ReportNotFoundError)
    async def report_not_found_handler(
        request: Request, exc: ReportNotFoundError
    ) -> ORJSONResponse:
        correlation_id = getattr(request.state, "correlation_id", None)
        return _error_response(
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="REPORT_NOT_FOUND",
            message=str(exc),
            correlation_id=correlation_id,
        )

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> ORJSONResponse:
        correlation_id = getattr(request.state, "correlation_id", None)
        return _error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="DOMAIN_VALIDATION_ERROR",
            message=str(exc),
            correlation_id=correlation_id,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> ORJSONResponse:
        """Catch-all for unexpected errors — never leak internals."""
        correlation_id = getattr(request.state, "correlation_id", None)
        return _error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="INTERNAL_SERVER_ERROR",
            message="An unexpected error occurred. Please try again later.",
            correlation_id=correlation_id,
        )
