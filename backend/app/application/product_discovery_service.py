"""Application service: search EVERY store for one catalogue product.

Used (a) right after an admin adds a product (background task on the web
instance) and (b) by the scheduled discovery job for all products, so new
stores/sellers are picked up over time. One store failing never stops the
others; the product's discovery_state/note tell the UI what happened.
"""

import logging
from datetime import timedelta

from ..domain.consensus import as_utc
from ..domain.constants import AcquisitionMethod, DiscoveryState
from ..infrastructure.models import utcnow
from ..infrastructure.repositories import ProductRepository, StoreRepository
from ..ports.retailers import RetailerAdapter
from .discovery_service import DiscoveryService

log = logging.getLogger("price_compare.discovery")

# A RUNNING state older than this is a crashed run, not a live one.
STALE_RUN = timedelta(minutes=30)


def search_query(brand: str, model: str) -> str:
    """Brand + model as a store search query, without doubling the brand when
    the model already starts with it (e.g. brand OnePlus, model OnePlus 15)."""
    return model if model.lower().startswith(brand.lower()) else f"{brand} {model}"


class ProductDiscoveryService:
    def __init__(
        self,
        db,
        adapters: dict[str, RetailerAdapter],
        *,
        skip_browser: bool = False,
        max_products: int = 12,
    ):
        self.db = db
        self.adapters = adapters
        self.skip_browser = skip_browser
        self.max_products = max_products
        self.products = ProductRepository(db)
        self.stores = StoreRepository(db)

    def is_running(self, product) -> bool:
        if product.discovery_state != DiscoveryState.RUNNING:
            return False
        started = product.discovery_updated_at
        return bool(started and as_utc(started) > utcnow() - STALE_RUN)

    def _set_state(self, product, state, note):
        product.discovery_state = state
        product.discovery_note = note[:300]
        product.discovery_updated_at = utcnow()
        self.db.commit()

    def discover_product(self, product_id: int) -> dict:
        product = self.products.by_id(product_id)
        if product is None:
            raise ValueError(f"unknown product: {product_id}")
        if self.is_running(product):
            return {"product_id": product_id, "skipped": "already running"}
        query = search_query(product.brand, product.model)
        self._set_state(product, DiscoveryState.RUNNING, f"searching stores for '{query}'")
        per_store: dict[str, dict] = {}
        totals = {"live": 0, "pending_review": 0, "blocked": 0, "errors": 0, "stores": 0}
        for store in self.stores.all():
            adapter = self.adapters.get(store.name)
            if adapter is None:
                continue  # e.g. Croma / Reliance: consensus-only stores
            if self.skip_browser and store.acquisition_method == AcquisitionMethod.BROWSER:
                per_store[store.name] = {"skipped": "browser adapters disabled here"}
                continue
            totals["stores"] += 1
            try:
                summary = DiscoveryService(self.db, self.adapters).discover(
                    store.name, query, fetch_products=True, max_products=self.max_products
                )
            except Exception as e:  # per-store isolation: one bad store never stops the run
                self.db.rollback()
                self.stores.mark_error(store, f"discovery {type(e).__name__}: {e}")
                per_store[store.name] = {"error": f"{type(e).__name__}: {e}"[:200]}
                totals["errors"] += 1
                log.warning("discovery failed for %s / %s: %s", store.name, query, e)
                continue
            if summary.get("blocked"):
                self.stores.mark_error(store, f"blocked: {summary['blocked']}")
                totals["blocked"] += 1
            totals["live"] += summary.get("live", 0)
            totals["pending_review"] += summary.get("pending_review", 0)
            per_store[store.name] = summary
        product = self.products.by_id(product_id)  # re-read after per-store commits/rollbacks
        note = (
            f"searched {totals['stores']} stores: {totals['live']} listing(s) live, "
            f"{totals['pending_review']} waiting for review, {totals['blocked']} store(s) "
            f"blocked, {totals['errors']} error(s)"
        )
        state = (
            DiscoveryState.FAILED
            if totals["stores"] and totals["errors"] + totals["blocked"] == totals["stores"]
            else DiscoveryState.DONE
        )
        self._set_state(product, state, note)
        log.info("discovery %s: %s", query, note)
        return {"product_id": product_id, "query": query, "totals": totals, "stores": per_store}


def discover_products(
    session_factory,
    adapters: dict[str, RetailerAdapter],
    *,
    product_ids: list[int] | None = None,
    skip_browser: bool = False,
    max_products: int = 12,
) -> list[dict]:
    """Run discovery for the given products (default: all) with its own
    session. Safe to call from a background thread or a cron job."""
    db = session_factory()
    try:
        svc = ProductDiscoveryService(
            db, adapters, skip_browser=skip_browser, max_products=max_products
        )
        ids = product_ids or [p.id for p in svc.products.all()]
        results = []
        for pid in ids:
            try:
                results.append(svc.discover_product(pid))
            except Exception as e:  # noqa: BLE001 - keep going with the next product
                db.rollback()
                log.exception("discovery crashed for product %s", pid)
                results.append({"product_id": pid, "error": str(e)[:200]})
                product = svc.products.by_id(pid)
                if product is not None:
                    svc._set_state(product, DiscoveryState.FAILED, f"crashed: {e}")
        return results
    finally:
        db.close()
