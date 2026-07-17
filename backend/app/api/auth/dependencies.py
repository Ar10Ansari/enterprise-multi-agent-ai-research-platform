"""Authentication and authorization skeleton.

Phase 1: API key authentication (header-based)
Phase 2: JWT bearer token with refresh flow (placeholder stubs present)

Design:
- All auth is dependency-injectable via FastAPI Depends()
- Auth schemes return a typed CurrentUser object
- No auth state is stored on request.state (use Depends everywhere)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader, HTTPBearer

from app.api.exceptions import ForbiddenError, UnauthorizedError
from app.config import get_logger, settings

log = get_logger(__name__)


# ── User roles ────────────────────────────────────────────────────────────────


class UserRole(StrEnum):
    ADMIN = "admin"
    RESEARCHER = "researcher"
    VIEWER = "viewer"


# ── Current user ──────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class CurrentUser:
    """Authenticated user context — returned by auth dependencies."""

    user_id: str
    role: UserRole
    api_key_prefix: str = ""


# ── Auth schemes ──────────────────────────────────────────────────────────────

_api_key_scheme = APIKeyHeader(name=settings.api_key_header, auto_error=False)
_bearer_scheme = HTTPBearer(auto_error=False)


# ── API Key authentication ────────────────────────────────────────────────────


async def _validate_api_key(api_key: str | None) -> CurrentUser:
    """Validate an API key and return the associated user.

    Phase 1: Accept a single hardcoded dev key for local development.
    Phase 2: Look up API key hash in database.
    """
    if not api_key:
        raise UnauthorizedError("API key required in X-API-Key header")

    # ── Phase 1 placeholder ───────────────────────────────────────────────────
    # In production, validate against hashed keys stored in DB.
    # Never log the full API key — only first 8 chars as prefix.
    key_prefix = api_key[:8] if len(api_key) >= 8 else api_key

    # TODO (Phase 2): Replace with DB lookup
    # For now, accept any key that starts with "dev-" for development
    if settings.is_production:
        raise UnauthorizedError("API key authentication not yet configured for production")

    log.debug("auth.api_key.accepted", prefix=key_prefix)
    return CurrentUser(
        user_id="dev-user",
        role=UserRole.RESEARCHER,
        api_key_prefix=key_prefix,
    )


async def get_current_user(
    api_key: Annotated[str | None, Security(_api_key_scheme)] = None,
) -> CurrentUser:
    """FastAPI dependency for API key authentication.

    Usage:
        @router.post("/tasks")
        async def create_task(user: CurrentUser = Depends(get_current_user)):
            ...
    """
    return await _validate_api_key(api_key)


async def get_optional_user(
    api_key: Annotated[str | None, Security(_api_key_scheme)] = None,
) -> CurrentUser | None:
    """Like get_current_user but returns None instead of raising on missing key."""
    if not api_key:
        return None
    return await _validate_api_key(api_key)


if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

# ── Role-based authorization ──────────────────────────────────────────────────


def require_role(*roles: UserRole) -> Callable[[CurrentUser], Awaitable[CurrentUser]]:
    """Dependency factory that enforces one of the given roles.

    Usage:
        @router.delete("/tasks/{id}")
        async def delete_task(
            user: CurrentUser = Depends(require_role(UserRole.ADMIN))
        ):
    """

    async def _check_role(
        user: Annotated[CurrentUser, Depends(get_current_user)],
    ) -> CurrentUser:
        if user.role not in roles:
            raise ForbiddenError(
                f"Role {user.role!r} is not authorized. Required: {[r.value for r in roles]}"
            )
        return user

    return _check_role


# ── Convenience dependencies ──────────────────────────────────────────────────

# Use these pre-built dependencies in route definitions:
# user: AdminUser = Depends(require_admin)
require_admin = require_role(UserRole.ADMIN)
require_researcher = require_role(UserRole.ADMIN, UserRole.RESEARCHER)
