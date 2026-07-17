"""Request/response access logging middleware."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.config import get_logger

if TYPE_CHECKING:
    from starlette.requests import Request
    from starlette.responses import Response

log = get_logger(__name__)

# Paths excluded from access logging (health checks generate too much noise)
_EXCLUDED_PATHS = frozenset({"/api/v1/health", "/api/v1/ready", "/favicon.ico"})


class LoggingMiddleware(BaseHTTPMiddleware):
    """ASGI middleware that logs structured access records for every request."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in _EXCLUDED_PATHS:
            return await call_next(request)

        start = time.perf_counter()
        response: Response | None = None

        try:
            response = await call_next(request)
            duration_ms = int((time.perf_counter() - start) * 1000)
            log.info(
                "http.request",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=duration_ms,
                client_host=request.client.host if request.client else "unknown",
            )
            return response
        except Exception as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            log.error(
                "http.request.error",
                method=request.method,
                path=request.url.path,
                duration_ms=duration_ms,
                error=str(exc),
            )
            raise
