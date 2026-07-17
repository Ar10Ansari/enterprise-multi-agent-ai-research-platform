"""Correlation ID middleware — injects a unique X-Correlation-ID into every request.

The correlation ID is:
1. Read from incoming X-Correlation-ID header (if provided by upstream)
2. Generated fresh (UUID4) if not provided
3. Bound into the structlog context for all log output
4. Returned in the response X-Correlation-ID header
5. Stored in request.state.correlation_id for exception handlers
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

if TYPE_CHECKING:
    from starlette.requests import Request
    from starlette.responses import Response

CORRELATION_ID_HEADER = "X-Correlation-ID"


class CorrelationIDMiddleware(BaseHTTPMiddleware):
    """ASGI middleware that manages correlation IDs for distributed tracing."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Prefer client-supplied ID (for upstream tracing), otherwise generate
        correlation_id = request.headers.get(CORRELATION_ID_HEADER) or str(uuid.uuid4())

        # Store on request state — accessible in exception handlers
        request.state.correlation_id = correlation_id

        # Bind to structlog context — propagates to all log calls in this request
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            correlation_id=correlation_id,
            method=request.method,
            path=request.url.path,
        )

        response = await call_next(request)

        # Echo correlation ID in response header
        response.headers[CORRELATION_ID_HEADER] = correlation_id
        return response
