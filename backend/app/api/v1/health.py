"""Health check endpoints — liveness and readiness probes.

/health — liveness probe (is the process alive?)
/ready  — readiness probe (are dependencies healthy?)
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import ORJSONResponse

from app.config import settings
from app.infrastructure.cache.redis_client import redis_health_check
from app.infrastructure.db.session import _get_engine

router = APIRouter(tags=["health"])


@router.get("/health", summary="Liveness probe")
async def health() -> ORJSONResponse:
    """Returns 200 if the application process is running."""
    return ORJSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "service": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
        },
    )


@router.get("/ready", summary="Readiness probe")
async def ready() -> ORJSONResponse:
    """Returns 200 if all critical dependencies are reachable.

    Returns 503 if any dependency is unhealthy.
    Used by load balancers to route traffic only to ready instances.
    """
    checks: dict[str, str] = {}
    all_ok = True

    # Check PostgreSQL
    try:
        engine = _get_engine()
        async with engine.connect() as conn:
            await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error: {type(exc).__name__}"
        all_ok = False

    # Check Redis
    redis_ok = await redis_health_check()
    checks["redis"] = "ok" if redis_ok else "error: unreachable"
    if not redis_ok:
        all_ok = False

    status_code = 200 if all_ok else 503
    return ORJSONResponse(
        status_code=status_code,
        content={
            "status": "ok" if all_ok else "degraded",
            "checks": checks,
        },
    )
