"""Refresh service tests using a FAKE RetailerAdapter injected through the
registry — this is the point of the port: the service is tested without
touching any real retailer module (mock tested only)."""

from app.application.refresh_service import RefreshService
from app.domain.extraction import Extraction
from app.models import Listing, Store, Variant
from app.ports.retailers import RetailerBlocked

TITLE = "Samsung Galaxy S25 5G (Mint, 12GB RAM, 256GB Storage)"


class FakeAdapter:
    store_name = "Amazon.in"

    def __init__(self, behaviour):
        self.behaviour = behaviour

    def search(self, query):
        return []

    def fetch_product(self, url):
        if self.behaviour == "blocked":
            raise RetailerBlocked("access denied (status 403)")
        return Extraction(
            title=TITLE,
            price=63000,
            mrp=95000,
            in_stock=True,
            seller="Fake Seller",
            source="html",
            product_url=url,
        )


def _seed_listing(db):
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
    return store


def test_refresh_records_new_reading_and_health(db):
    store = _seed_listing(db)
    summary = RefreshService(db, {"Amazon.in": FakeAdapter("ok")}).refresh_listings()
    assert summary["refreshed"] == 1
    db.refresh(store)
    assert store.last_success_at is not None and store.last_error is None


def test_refresh_blocked_store_recorded_not_raised(db):
    store = _seed_listing(db)
    summary = RefreshService(db, {"Amazon.in": FakeAdapter("blocked")}).refresh_listings()
    assert summary["blocked"] == 1 and summary["refreshed"] == 0
    db.refresh(store)
    assert "blocked" in (store.last_error or "")
