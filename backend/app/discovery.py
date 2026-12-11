"""Back-compat entrypoint -> app.application.discovery_service.
Default-registry construction lives here (composition), not in the service."""
from .adapters.registry import build_registry
from .application.discovery_service import DiscoveryService
from .config import get_settings


def discover_amazon(db, query: str, fetch_products: bool = True, max_products: int = 8) -> dict:
    return DiscoveryService(db, build_registry(get_settings())).discover(
        "Amazon.in", query, fetch_products, max_products)


def discover_flipkart(db, query: str, fetch_products: bool = True, max_products: int = 8) -> dict:
    return DiscoveryService(db, build_registry(get_settings())).discover(
        "Flipkart", query, fetch_products, max_products)


__all__ = ["DiscoveryService", "discover_amazon", "discover_flipkart"]
