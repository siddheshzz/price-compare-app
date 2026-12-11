"""Back-compat entrypoint -> app.application.refresh_service.
Default-registry construction lives here (composition), not in the service."""

from .adapters.registry import build_registry
from .application.refresh_service import RefreshService, start_scheduler
from .config import get_settings


def refresh_listings(db, max_listings: int = 20, adapters=None) -> dict:
    if adapters is None:
        adapters = build_registry(get_settings())
    return RefreshService(db, adapters).refresh_listings(max_listings)


__all__ = ["RefreshService", "refresh_listings", "start_scheduler"]
