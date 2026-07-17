"""Redis client — async connection pool with TTL-scoped operations."""

from __future__ import annotations

import redis.asyncio as aioredis

from app.config import get_logger, settings

log = get_logger(__name__)

_pool: aioredis.ConnectionPool | None = None
_client: aioredis.Redis | None = None


def _get_client() -> aioredis.Redis:
    """Return (or lazily create) the Redis client."""
    global _pool, _client
    if _client is None:
        _pool = aioredis.ConnectionPool.from_url(
            settings.redis_url_str,
            max_connections=settings.redis_max_connections,
            decode_responses=True,
        )
        _client = aioredis.Redis(connection_pool=_pool)
        log.info("redis.client.created")
    return _client


async def close_redis() -> None:
    """Close the Redis connection pool (call during shutdown)."""
    global _pool, _client
    if _client is not None:
        await _client.aclose()
        _client = None
        _pool = None
        log.info("redis.client.closed")


# ── Session / working memory ──────────────────────────────────────────────────


async def set_session(
    task_id: str,
    key: str,
    value: str,
    ttl: int | None = None,
) -> None:
    """Store a session value scoped to a task_id.

    Key pattern: session:{task_id}:{key}
    """
    r = _get_client()
    full_key = f"session:{task_id}:{key}"
    effective_ttl = ttl or settings.redis_session_ttl
    await r.setex(full_key, effective_ttl, value)


async def get_session(task_id: str, key: str) -> str | None:
    """Retrieve a session value scoped to a task_id."""
    r = _get_client()
    full_key = f"session:{task_id}:{key}"
    res = await r.get(full_key)
    if res is None:
        return None
    return res if isinstance(res, str) else res.decode("utf-8")


async def delete_session(task_id: str, key: str | None = None) -> None:
    """Delete session keys for a task.

    If key is None, deletes ALL session keys for the task.
    """
    r = _get_client()
    if key is not None:
        await r.delete(f"session:{task_id}:{key}")
    else:
        # Scan for all session keys for this task
        pattern = f"session:{task_id}:*"
        cursor = 0
        while True:
            scan_res = await r.scan(cursor, match=pattern, count=100)
            cursor, keys = scan_res
            if keys:
                await r.delete(*keys)
            if cursor == 0:
                break


# ── Caching ───────────────────────────────────────────────────────────────────


async def cache_set(key: str, value: str, ttl: int | None = None) -> None:
    """Set a cache value with TTL."""
    r = _get_client()
    effective_ttl = ttl or settings.redis_cache_ttl
    await r.setex(key, effective_ttl, value)


async def cache_get(key: str) -> str | None:
    """Get a cache value, returns None on miss."""
    r = _get_client()
    res = await r.get(key)
    if res is None:
        return None
    return res if isinstance(res, str) else res.decode("utf-8")


async def cache_delete(key: str) -> None:
    """Delete a cache key."""
    r = _get_client()
    await r.delete(key)


# ── Rate limiting ─────────────────────────────────────────────────────────────


async def rate_limit_check(
    identifier: str,
    max_requests: int,
    window_seconds: int,
) -> tuple[bool, int]:
    """Sliding window rate limiter using Redis.

    Returns:
        (is_allowed, current_count)
    """
    r = _get_client()
    key = f"ratelimit:{identifier}"

    # Atomic increment with expiry
    current = await r.incr(key)
    if current == 1:
        # First request in window — set expiry
        await r.expire(key, window_seconds)

    return current <= max_requests, int(current)


# ── Pub/Sub (WebSocket event broadcasting) ────────────────────────────────────


async def publish_event(channel: str, message: str) -> None:
    """Publish a message to a Redis pub/sub channel."""
    r = _get_client()
    await r.publish(channel, message)


async def task_event_channel(task_id: str) -> str:
    """Return the canonical pub/sub channel name for a task."""
    return f"task_events:{task_id}"


# ── Health check ──────────────────────────────────────────────────────────────


async def redis_health_check() -> bool:
    """Return True if Redis is reachable."""
    try:
        r = _get_client()
        await r.ping()
        return True
    except Exception:
        return False
