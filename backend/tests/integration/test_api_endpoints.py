"""Integration tests for API endpoints."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from httpx import AsyncClient


class TestHealthEndpoints:
    @pytest.mark.asyncio
    async def test_health_returns_200(self, async_client: AsyncClient):
        response = await async_client.get("/api/v1/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert "version" in body

    @pytest.mark.asyncio
    async def test_health_returns_service_name(self, async_client: AsyncClient):
        response = await async_client.get("/api/v1/health")
        assert response.status_code == 200
        body = response.json()
        assert "service" in body


class TestTaskEndpoints:
    @pytest.mark.asyncio
    async def test_submit_task_returns_202(self, async_client: AsyncClient):
        response = await async_client.post(
            "/api/v1/tasks",
            json={"query": "What are the competitive dynamics of enterprise AI platforms in 2026?"},
        )
        assert response.status_code == 202
        body = response.json()
        assert "task_id" in body
        assert body["status"] == "PENDING"
        assert "stream_url" in body

    @pytest.mark.asyncio
    async def test_submit_task_short_query_returns_422(self, async_client: AsyncClient):
        response = await async_client.post(
            "/api/v1/tasks",
            json={"query": "Too short"},
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_task_not_found_returns_404(self, async_client: AsyncClient):
        response = await async_client.get("/api/v1/tasks/550e8400-e29b-41d4-a716-446655440000")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_tasks_returns_empty_list(self, async_client: AsyncClient):
        response = await async_client.get("/api/v1/tasks")
        assert response.status_code == 200
        body = response.json()
        assert isinstance(body, list)

    @pytest.mark.asyncio
    async def test_submit_then_retrieve_task(self, async_client: AsyncClient):
        # Submit a task
        submit_response = await async_client.post(
            "/api/v1/tasks",
            json={"query": "Analyze the future of multi-agent AI research platforms in detail"},
        )
        assert submit_response.status_code == 202
        task_id = submit_response.json()["task_id"]

        # Retrieve the task
        get_response = await async_client.get(f"/api/v1/tasks/{task_id}")
        assert get_response.status_code == 200
        body = get_response.json()
        assert body["task_id"] == task_id
        assert body["status"] == "PENDING"

    @pytest.mark.asyncio
    async def test_correlation_id_in_response(self, async_client: AsyncClient):
        response = await async_client.get("/api/v1/health")
        assert "x-correlation-id" in response.headers

    @pytest.mark.asyncio
    async def test_correlation_id_echoed_from_request(self, async_client: AsyncClient):
        my_id = "test-correlation-id-12345"
        response = await async_client.get(
            "/api/v1/health",
            headers={"X-Correlation-ID": my_id},
        )
        assert response.headers.get("x-correlation-id") == my_id
