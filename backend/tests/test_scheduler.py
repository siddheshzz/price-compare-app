"""Scheduler refresh tests with fake fetchers — mock tested only for the
refresh loop itself (real retailer fetching was live-tested in M2/M4)."""
from app import scheduler
from app.models import Listing, Store, Variant
from app.retailers.common import RetailerBlocked
from app.services import record_extraction
from app.validation import Extraction


def _seed_listing(db):
    store = db.query(Store).filter_by(name="Amazon.in").first()
    variant = next(v for v in db.query(Variant).all()
                   if v.product.model == "Galaxy S25" and v.storage_gb == 256)
    url = "https://www.amazon.in/dp/B0TEST0001"
    db.add(Listing(variant_id=variant.id, store_id=store.id, product_url=url, enabled=True))
    db.commit()
    return store


def test_refresh_records_new_reading_and_health(db, monkeypatch):
    store = _seed_listing(db)

    def fake_fetch(url):
        return Extraction(title="Samsung Galaxy S25 5G (Mint, 12GB RAM, 256GB Storage)",
                          price=63000, mrp=95000, in_stock=True, seller="Fake Seller",
                          source="html", product_url=url)
    monkeypatch.setattr(scheduler.amazon_retailer, "fetch_product", fake_fetch)
    # FETCHERS was bound at import to the original function object:
    monkeypatch.setitem(scheduler.FETCHERS, "Amazon.in", fake_fetch)

    summary = scheduler.refresh_listings(db)
    assert summary["refreshed"] == 1
    db.refresh(store)
    assert store.last_success_at is not None and store.last_error is None


def test_refresh_blocked_store_recorded_not_raised(db, monkeypatch):
    store = _seed_listing(db)

    def blocked(url):
        raise RetailerBlocked("access denied (status 403)")
    monkeypatch.setitem(scheduler.FETCHERS, "Amazon.in", blocked)

    summary = scheduler.refresh_listings(db)
    assert summary["blocked"] == 1 and summary["refreshed"] == 0
    db.refresh(store)
    assert "blocked" in (store.last_error or "")
