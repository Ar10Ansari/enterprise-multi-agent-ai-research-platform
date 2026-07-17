"""V1 API router — aggregates all v1 endpoints."""

from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.reports import router as reports_router
from app.api.v1.tasks import router as tasks_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(health_router)
v1_router.include_router(tasks_router)
v1_router.include_router(reports_router)
