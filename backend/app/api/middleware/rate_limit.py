"""Rate limiting middleware using Redis sliding window."""

from __future__ import annotations

from typing import TYPE_CHECKING

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.api.exceptions import RateLimitExceededError
from app.config import get_logger, settings
from app.infrastructure.cache.redis_client import rate_limit_check

if TYPE_CHECKING:
    from starlette.requests import Request
    from starlette.responses import Response

log = get_logger(__name__)

# Paths excluded from rate limiting
_EXCLUDED_PATHS = frozenset({"/api/v1/health", "/api/v1/ready"})


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Redis-backed sliding window rate limiter.

    Identifier: client IP address (use API key in Phase 2 auth).
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not settings.rate_limit_enabled:
            response = await call_next(request)
            return response

        if request.url.path in _EXCLUDED_PATHS:
            response = await call_next(request)
            return response

        identifier = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or (
            request.client.host if request.client else "unknown"
        )

        is_allowed, current = await rate_limit_check(
            identifier=identifier,
            max_requests=settings.rate_limit_requests,
            window_seconds=settings.rate_limit_window,
        )

        if not is_allowed:
            log.warning(
                "rate_limit.exceeded",
                identifier=identifier,
                count=current,
                limit=settings.rate_limit_requests,
            )
            raise RateLimitExceededError()

        response = await call_next(request)
        # Inform clients of their rate limit status
        response.headers["X-RateLimit-Limit"] = str(settings.rate_limit_requests)
        response.headers["X-RateLimit-Remaining"] = str(
            max(0, settings.rate_limit_requests - current)
        )
        return response
