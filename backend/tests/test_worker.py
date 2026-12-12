"""Worker tests: one refresh pass + scheduler wiring (fake adapter, no network)."""

from datetime import UTC, datetime

from app.config import Settings
from app.domain.extraction import Extraction
from app.models import Listing, Store, Variant
from app.worker import build_scheduler, run_refresh_once


class FakeAdapter:
    store_name = "Amazon.in"

    def search(self, query):
        return []

    def fetch_product(self, url):
        return Extraction(
            title="Samsung Galaxy S25 5G (Mint, 12GB RAM, 256GB Storage)",
            price=63000,
            mrp=95000,
            in_stock=True,
            seller="Fake Seller",
            source="html",
            product_url=url,
        )


def _settings(**kw):
    base = dict(database_url="sqlite:///:memory:", refresh_hours=6)
    base.update(kw)
    return Settings(**base)


def _seed(db):
    store = db.query(Store).filter_by(name="Amazon.in").first()
    variant = next(
        v
        for v in db.query(Variant).all()
        if v.product.model == "Galaxy S25" and v.storage_gb == 256
    )
    db.add(
        Listing(
            variant_id=variant.id,
            store_id=store.id,
            product_url="https://www.amazon.in/dp/B0TEST0001",
            enabled=True,
        )
    )
    db.commit()


def test_run_refresh_once_with_injected_registry(db):
    _seed(db)
    summary = run_refresh_once(
        _settings(), session_factory=lambda: db, registry={"Amazon.in": FakeAdapter()}
    )
    assert summary["refreshed"] == 1


def test_scheduler_runs_on_start_by_default():
    sched = build_scheduler(_settings(), job=lambda: None)
    job = sched.get_job("refresh_listings")
    assert job is not None and job.next_run_time is not None
    assert abs((job.next_run_time - datetime.now(UTC)).total_seconds()) < 60


def test_scheduler_interval_only_when_run_on_start_disabled():
    sched = build_scheduler(_settings(worker_run_on_start=False), job=lambda: None)
    # APScheduler computes next_run_time on start only when not explicitly set;
    # with run_on_start disabled we pass None above, and apscheduler assigns
    # now+interval once started — assert the job trigger instead.
    job = sched.get_job("refresh_listings")
    assert "interval" in str(job.trigger)
