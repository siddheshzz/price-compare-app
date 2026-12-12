"""Application service: refresh of enabled listings.

Run by the standalone worker process (app/worker.py) on a timer, or on
demand via POST /automate/refresh-now. Retailer-agnostic: iterates enabled
listings and calls the registered adapter for that listing's store. Stores
without an adapter (Croma, Reliance Digital) are skipped — never forced.
"""

import logging

from ..domain.matching import parse_title
from ..infrastructure.repositories import ListingRepository, StoreRepository
from ..ports.retailers import RetailerAdapter, RetailerBlocked
from .price_service import PriceService

log = logging.getLogger("price_compare.refresh")


class RefreshService:
    def __init__(self, db, adapters: dict[str, RetailerAdapter]):
        self.db = db
        self.adapters = adapters
        self.listings = ListingRepository(db)
        self.stores = StoreRepository(db)
        self.prices = PriceService(db)

    def refresh_listings(self, max_listings: int | None = None) -> dict:
        summary = {"refreshed": 0, "blocked": 0, "errors": 0, "skipped": 0}
        for listing in self.listings.enabled(max_listings):
            store = self.stores.by_id(listing.store_id)
            adapter = self.adapters.get(store.name) if store else None
            if not adapter:
                summary["skipped"] += 1
                continue
            try:
                extraction = self._extraction_for_listing(adapter, listing)
                if extraction is None:
                    raise ValueError("no matching variant on fetched page")
                self.prices.record_extraction(extraction, store.name)
                self.stores.mark_success(store)
                summary["refreshed"] += 1
                log.info(
                    "refreshed %s listing=%s price=%s", store.name, listing.id, extraction.price
                )
            except RetailerBlocked as e:
                self.stores.mark_error(store, f"blocked: {e}")
                summary["blocked"] += 1
                log.warning("retailer blocked %s: %s", store.name, e)
            except Exception as e:  # per-listing isolation
                self.stores.mark_error(store, f"{type(e).__name__}: {e}")
                summary["errors"] += 1
                log.warning("refresh failed for %s %s: %s", store.name, listing.product_url, e)
        return summary

    def _extraction_for_listing(self, adapter, listing):
        """fetch_all adapters (Apple): pick the variant matching this listing."""
        fetch_all = getattr(adapter, "fetch_all", None)
        if fetch_all is None:
            return adapter.fetch_product(listing.product_url)
        for extraction in fetch_all(listing.product_url):
            variant = self.prices.find_variant(parse_title(extraction.title))
            if variant is not None and variant.id == listing.variant_id:
                return extraction
        return None
