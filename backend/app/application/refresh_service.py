"""Application service: periodic refresh of enabled listings (Milestone 6).

Retailer-agnostic: iterates enabled listings and calls the registered
adapter for that listing's store. Stores without an adapter (Croma,
Reliance Digital, Vijay Sales) are skipped — never forced.
"""

import logging

from ..config import Settings, get_settings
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

    def refresh_listings(self, max_listings: int = 20) -> dict:
        summary = {"refreshed": 0, "blocked": 0, "errors": 0, "skipped": 0}
        for listing in self.listings.enabled(max_listings):
            store = self.stores.by_id(listing.store_id)
            adapter = self.adapters.get(store.name) if store else None
            if not adapter:
                summary["skipped"] += 1
                continue
            try:
                extraction = adapter.fetch_product(listing.product_url)
                self.prices.record_extraction(extraction, store.name)
                self.stores.mark_success(store)
                summary["refreshed"] += 1
            except RetailerBlocked as e:
                self.stores.mark_error(store, f"blocked: {e}")
                summary["blocked"] += 1
                log.warning("retailer blocked %s: %s", store.name, e)
            except Exception as e:  # per-listing isolation
                self.stores.mark_error(store, f"{type(e).__name__}: {e}")
                summary["errors"] += 1
                log.warning("refresh failed for %s %s: %s", store.name, listing.product_url, e)
        return summary


def start_scheduler(settings: Settings | None = None) -> None:
    """Opt-in APScheduler job (ENABLE_SCHEDULER=1). Composition stays here:
    scheduler builds a fresh session + registry per run."""
    settings = settings or get_settings()
    logging.basicConfig(level=logging.INFO)
    from apscheduler.schedulers.background import BackgroundScheduler

    from ..adapters.registry import build_registry
    from ..infrastructure.database import SessionLocal

    def job():
        db = SessionLocal()
        try:
            log.info(
                "scheduled refresh: %s",
                RefreshService(db, build_registry(settings)).refresh_listings(),
            )
        finally:
            db.close()

    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(job, "interval", hours=settings.refresh_hours, id="refresh_listings")
    scheduler.start()
    log.info("scheduler started: refresh every %sh", settings.refresh_hours)
