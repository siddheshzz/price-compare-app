"""Composition helpers for routers: DB session + adapter registry.

Routers never construct concrete retailers or engines themselves.
"""

from functools import lru_cache

from ..adapters.registry import build_registry
from ..config import get_settings
from ..infrastructure.database import get_db  # re-exported for routers


@lru_cache(maxsize=1)
def _registry():
    return build_registry(get_settings())


def get_registry():
    return _registry()


__all__ = ["get_db", "get_registry"]
