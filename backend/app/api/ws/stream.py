"""WebSocket endpoint for real-time agent progress streaming."""

from __future__ import annotations

import asyncio
import contextlib
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import get_logger
from app.infrastructure.cache.redis_client import _get_client, task_event_channel

log = get_logger(__name__)
router = APIRouter(tags=["streaming"])


@router.websocket("/tasks/{task_id}/stream")
async def stream_task_events(websocket: WebSocket, task_id: str) -> None:
    """Stream real-time agent progress events for a task.

    Subscribes to the Redis pub/sub channel `task_events:{task_id}` and
    forwards JSON messages to the connected WebSocket client.

    Messages:
        {"event": "agent_started", "agent": "planner", "timestamp": "..."}
        {"event": "agent_completed", "agent": "planner", "duration_ms": 2100}
        {"event": "progress", "message": "Retriever found 14 chunks"}
        {"event": "report_ready", "task_id": "...", "report_url": "..."}
        {"event": "error", "message": "..."}
    """
    await websocket.accept()
    log.info("ws.connected", task_id=task_id)

    channel = await task_event_channel(task_id)
    redis = _get_client()
    pubsub = redis.pubsub()

    try:
        await pubsub.subscribe(channel)

        # Send connection acknowledgement
        await websocket.send_json({"event": "connected", "task_id": task_id, "channel": channel})

        while True:
            # Non-blocking message poll
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)

            if message and message["type"] == "message":
                data = message.get("data", "")
                try:
                    payload = json.loads(data)
                except (json.JSONDecodeError, TypeError):
                    payload = {"event": "raw", "data": str(data)}

                await websocket.send_json(payload)

                # Close connection when final event received
                if payload.get("event") in ("report_ready", "error", "cancelled"):
                    break

            # Yield control briefly to avoid busy-wait
            await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        log.info("ws.disconnected", task_id=task_id)
    except Exception as exc:
        log.error("ws.error", task_id=task_id, error=str(exc))
        with contextlib.suppress(Exception):
            await websocket.send_json({"event": "error", "message": str(exc)})
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.close()
        log.info("ws.closed", task_id=task_id)
