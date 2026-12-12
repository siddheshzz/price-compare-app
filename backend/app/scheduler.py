"""Back-compat shim. Periodic refreshing now runs in the standalone worker
process (app/worker.py); this module only re-exports the refresh service
and a one-off refresh helper for scripts."""

from .adapters.registry import build_registry
from .application.refresh_service import RefreshService
from .config import get_settings
from .worker import run_refresh_once


def refresh_listings(db, max_listings: int | None = None, adapters=None) -> dict:
    if adapters is None:
        adapters = build_registry(get_settings())
    return RefreshService(db, adapters).refresh_listings(max_listings)


__all__ = ["RefreshService", "refresh_listings", "run_refresh_once"]
