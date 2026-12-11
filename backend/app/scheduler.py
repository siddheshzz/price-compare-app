"""Basic automation (AGENT.md Milestone 6): periodic refresh of enabled listings.

Deliberately simple: APScheduler interval job re-fetches each enabled
listing's product page (1s+ delay inside fetch_html, low volume, stops on
RetailerBlocked per store) and appends a new reading. Store health
(last_success_at / last_error) is updated per attempt. Scheduling is opt-in
(ENABLE_SCHEDULER=1, PRICE_REFRESH_HOURS, default 6h) so tests/dev servers
never silently hammer retailers.
"""
import logging
import os

from .models import Listing, Store, utcnow
from .retailers import amazon as amazon_retailer
from .retailers import flipkart as flipkart_retailer
from .retailers.common import RetailerBlocked
from .services import record_extraction

log = logging.getLogger("price_compare.scheduler")
FETCHERS = {"Amazon.in": amazon_retailer.fetch_product,
            "Flipkart": flipkart_retailer.fetch_product}


def refresh_listings(db, max_listings: int = 20) -> dict:
    summary = {"refreshed": 0, "blocked": 0, "errors": 0, "skipped": 0}
    listings = db.query(Listing).filter_by(enabled=True).limit(max_listings).all()
    for listing in listings:
        store = db.get(Store, listing.store_id)
        fetch = FETCHERS.get(store.name) if store else None
        if not fetch:
            summary["skipped"] += 1  # Croma/Reliance/Vijay: no automated fetcher
            continue
        try:
            extraction = fetch(listing.product_url)
            record_extraction(db, extraction, store.name)
            store.last_success_at = utcnow()
            store.last_error = None
            db.commit()
            summary["refreshed"] += 1
        except RetailerBlocked as e:
            store.last_error = f"blocked: {e}"[:300]
            db.commit()
            summary["blocked"] += 1
            log.warning("retailer blocked %s: %s", store.name, e)
        except Exception as e:  # per-listing isolation: one failure never kills the run
            store.last_error = f"{type(e).__name__}: {e}"[:300]
            db.commit()
            summary["errors"] += 1
            log.warning("refresh failed for %s %s: %s", store.name, listing.product_url, e)
    return summary


def start_scheduler() -> None:
    logging.basicConfig(level=logging.INFO)
    from apscheduler.schedulers.background import BackgroundScheduler
    from .database import SessionLocal

    def job():
        db = SessionLocal()
        try:
            log.info("scheduled refresh: %s", refresh_listings(db))
        finally:
            db.close()

    hours = float(os.environ.get("PRICE_REFRESH_HOURS", "6"))
    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(job, "interval", hours=hours, id="refresh_listings")
    scheduler.start()
    log.info("scheduler started: refresh every %sh", hours)
