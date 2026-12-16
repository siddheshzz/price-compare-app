"""Composition helpers for routers: DB session + adapter registry.

Routers never construct concrete retailers or engines themselves.
"""

import hmac
from functools import lru_cache

from fastapi import Header, HTTPException

from ..adapters.registry import build_registry
from ..config import get_settings
from ..infrastructure.database import get_db  # re-exported for routers


@lru_cache(maxsize=1)
def _registry():
    return build_registry(get_settings())


def get_registry():
    return _registry()


def get_session_factory():
    """Session factory for background tasks (they outlive the request session)."""
    from ..infrastructure.database import SessionLocal

    return SessionLocal


def require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    """Admin endpoints need the X-Admin-Key header to equal ADMIN_KEY.
    No ADMIN_KEY configured -> admin API disabled entirely (fail closed)."""
    key = get_settings().admin_key
    if not key:
        raise HTTPException(status_code=503, detail="admin is disabled: set ADMIN_KEY")
    if not x_admin_key or not hmac.compare_digest(x_admin_key.encode(), key.encode()):
        raise HTTPException(status_code=401, detail="invalid admin key")


__all__ = ["get_db", "get_registry", "get_session_factory", "require_admin"]
