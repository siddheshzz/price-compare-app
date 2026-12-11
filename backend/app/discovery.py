"""Back-compat entrypoint -> app.application.discovery_service.
Default-registry construction lives here (composition), not in the service."""

from .adapters.registry import build_registry
from .application.discovery_service import DiscoveryService
from .config import get_settings
from .domain.constants import StoreName


def discover_amazon(db, query: str, fetch_products: bool = True, max_products: int = 8) -> dict:
    return DiscoveryService(db, build_registry(get_settings())).discover(
        StoreName.AMAZON_IN, query, fetch_products, max_products
    )


def discover_flipkart(db, query: str, fetch_products: bool = True, max_products: int = 8) -> dict:
    return DiscoveryService(db, build_registry(get_settings())).discover(
        StoreName.FLIPKART, query, fetch_products, max_products
    )


__all__ = ["DiscoveryService", "discover_amazon", "discover_flipkart"]
