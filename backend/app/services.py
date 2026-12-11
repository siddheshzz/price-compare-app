"""Back-compat shim -> app.application.price_service."""

from .application.price_service import PriceService, find_variant, record_extraction

__all__ = ["PriceService", "find_variant", "record_extraction"]
