"""Back-compat shim -> app.application.catalogue_service."""

from .application.catalogue_service import PRODUCTS, STORES, seed_catalogue

__all__ = ["PRODUCTS", "STORES", "seed_catalogue"]
