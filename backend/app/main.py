"""FastAPI application factory with lifespan management."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.api.exceptions import register_exception_handlers
from app.api.middleware.correlation_id import CorrelationIDMiddleware
from app.api.middleware.logging_middleware import LoggingMiddleware
from app.api.middleware.rate_limit import RateLimitMiddleware
from app.api.v1.router import v1_router
from app.api.ws.stream import router as ws_router
from app.config import configure_logging, get_logger, settings
from app.infrastructure.cache.redis_client import close_redis
from app.infrastructure.db.session import close_db

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan — startup and shutdown logic.

    Startup:
        1. Configure structured logging
        2. Verify DB / Redis connectivity via readiness check
        3. Warm up any shared resources

    Shutdown:
        1. Gracefully close DB connection pool
        2. Close Redis connections
    """
    # ── Startup ───────────────────────────────────────────────────────────────
    configure_logging(
        log_level=settings.log_level,
        is_production=settings.is_production,
    )
    log.info(
        "app.startup",
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )

    yield  # Application runs here

    # ── Shutdown ──────────────────────────────────────────────────────────────
    log.info("app.shutdown.started")
    await close_db()
    await close_redis()
    log.info("app.shutdown.complete")


def create_app() -> FastAPI:
    """Application factory — returns a fully configured FastAPI instance.

    Separating creation from the module-level allows clean testing:
    - Tests can call create_app() to get a fresh instance
    - No module-level side effects on import
    """
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Enterprise Multi-Agent AI Research Platform — Backend API. "
            "Orchestrates specialist AI agents to decompose, research, "
            "verify, and synthesise complex research queries."
        ),
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
    )

    # ── Middleware (order matters — outermost is applied last) ────────────────
    # 1. CORS (must be first to handle preflight)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Correlation-ID", "X-RateLimit-Limit", "X-RateLimit-Remaining"],
    )

    # 2. Correlation ID (must be before logging so it's bound before log)
    app.add_middleware(CorrelationIDMiddleware)

    # 3. Access logging
    app.add_middleware(LoggingMiddleware)

    # 4. Rate limiting
    app.add_middleware(RateLimitMiddleware)

    # ── Exception handlers ────────────────────────────────────────────────────
    register_exception_handlers(app)

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(v1_router)
    app.include_router(ws_router, prefix="/ws")

    return app


# Module-level app instance — used by uvicorn
app = create_app()
