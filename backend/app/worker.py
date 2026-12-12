"""Standalone background worker: periodically refreshes all enabled listings.

Run as its own process (never inside the web server):

    python -m app.worker            # local
    docker compose up worker        # Docker (separate `worker` service)

Behaviour:
- runs one refresh immediately at startup (WORKER_RUN_ON_START, default on),
  so prices never sit stale just because the stack restarted;
- then repeats every PRICE_REFRESH_HOURS hours (default 6);
- each run refreshes ALL enabled listings unless REFRESH_MAX_LISTINGS caps it;
- a failing run is logged and the loop continues to the next tick;
- Ctrl-C / SIGTERM shuts the scheduler down cleanly.
"""

import logging
from datetime import UTC, datetime

from .adapters.registry import build_registry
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


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = get_settings()
    init_db()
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
