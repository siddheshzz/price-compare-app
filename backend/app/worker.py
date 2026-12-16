"""Standalone background worker: periodically refreshes all enabled listings.

Run as its own process (never inside the web server):

    python -m app.worker            # local: scheduler (refresh every N hours)
    docker compose up worker        # Docker (separate `worker` service)
    python -m app.worker refresh    # one refresh pass, then exit (cron jobs)
    python -m app.worker discover   # search every store for every product, then exit

Behaviour:
- runs one refresh immediately at startup (WORKER_RUN_ON_START, default on),
  so prices never sit stale just because the stack restarted;
- then repeats every PRICE_REFRESH_HOURS hours (default 6);
- each run refreshes ALL enabled listings unless REFRESH_MAX_LISTINGS caps it;
- a failing run is logged and the loop continues to the next tick;
- Ctrl-C / SIGTERM shuts the scheduler down cleanly.
"""

import json
import logging
import sys
from datetime import UTC, datetime

from .adapters.registry import build_registry
from .application.product_discovery_service import discover_products
from .application.refresh_service import RefreshService
from .config import Settings, get_settings
from .infrastructure.database import SessionLocal, init_db

log = logging.getLogger("price_compare.worker")


def run_refresh_once(settings: Settings, session_factory=SessionLocal, registry=None) -> dict:
    """One refresh pass over all enabled listings (own DB session, always closed)."""
    db = session_factory()
    try:
        adapters = registry if registry is not None else build_registry(settings)
        limit = settings.refresh_max_listings or None
        summary = RefreshService(db, adapters).refresh_listings(limit)
        log.info("refresh complete: %s", summary)
        return summary
    finally:
        db.close()


def run_discovery_once(
    settings: Settings, session_factory=SessionLocal, registry=None, product_ids=None
) -> list[dict]:
    """Search every registered store for every catalogue product (or the given
    ids): finds listings for new products and new sellers for old ones."""
    adapters = registry if registry is not None else build_registry(settings)
    return discover_products(
        session_factory,
        adapters,
        product_ids=product_ids,
        skip_browser=settings.discovery_skip_browser,
        max_products=settings.discovery_max_products,
    )


def build_scheduler(settings: Settings, job):
    """BlockingScheduler with the refresh job; optionally fires once at startup."""
    from apscheduler.schedulers.blocking import BlockingScheduler

    scheduler = BlockingScheduler(timezone=UTC)
    scheduler.add_job(
        job,
        "interval",
        hours=settings.refresh_hours,
        id="refresh_listings",
        max_instances=1,
        coalesce=True,
        next_run_time=datetime.now(UTC) if settings.worker_run_on_start else None,
    )
    return scheduler


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    argv = sys.argv[1:] if argv is None else argv
    settings = get_settings()
    init_db()
    if argv and argv[0] == "refresh":
        print(json.dumps(run_refresh_once(settings), default=str))
        return
    if argv and argv[0] == "discover":
        ids = [int(x) for x in argv[1:]] or None
        results = run_discovery_once(settings, product_ids=ids)
        print(json.dumps([r.get("totals", r) for r in results], default=str))
        return
    scheduler = build_scheduler(settings, lambda: run_refresh_once(settings))
    log.info(
        "worker started: refresh every %sh (run_on_start=%s, max_listings=%s)",
        settings.refresh_hours,
        settings.worker_run_on_start,
        settings.refresh_max_listings or "all",
    )
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown(wait=False)
        log.info("worker stopped")


if __name__ == "__main__":
    main()
