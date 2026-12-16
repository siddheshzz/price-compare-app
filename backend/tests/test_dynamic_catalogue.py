"""Runtime catalogue: admin-added products, catalogue-driven matching,
listing confidence scoring + review queue, coverage, refresh re-verification.
Fake adapters only (no network)."""

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_registry
from app.application.refresh_service import RefreshService
from app.config import get_settings
from app.domain.constants import ListingMatch, ReadingStatus
from app.domain.extraction import Extraction
from app.domain.listing_match import AUTO_APPROVE_SCORE, assess_listing
from app.domain.matching import build_patterns, parse_title
from app.main import app
from app.models import Listing

KEY = "test-admin-key-123"
AMAZON, FLIPKART = "Amazon.in", "Flipkart"


def _ex(title, url, price, seller="Seller"):
    return Extraction(
        title=title, price=price, mrp=None, in_stock=True, seller=seller, product_url=url
    )


class FakeAmazon:
    store_name = AMAZON
    pages = {
        "https://a/1": _ex(
            "Google Pixel 10 (Obsidian, 12GB RAM, 256GB Storage)", "https://a/1", 79999
        ),
        "https://a/2": _ex("Google Pixel 10 Pro (Obsidian, 16GB RAM, 256GB)", "https://a/2", 99999),
        "https://a/3": _ex("Spigen case cover for Google Pixel 10 256GB", "https://a/3", 999),
    }

    def search(self, query):
        return [_ex(e.title, e.product_url, e.price, seller=None) for e in self.pages.values()]

    def fetch_product(self, url):
        return self.pages[url]


class FakeFlipkart:
    store_name = FLIPKART

    def search(self, query):
        # Same phone, but a price far below every other store: suspicious.
        return [_ex("Google Pixel 10 (Obsidian, 256 GB) (12 GB RAM)", "https://f/1", 15000)]

    def fetch_product(self, url):
        return self.search("")[0]


@pytest.fixture()
def admin(db, monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", KEY)
    get_settings.cache_clear()
    app.dependency_overrides[get_registry] = lambda: {
        AMAZON: FakeAmazon(),
        FLIPKART: FakeFlipkart(),
    }
    client = TestClient(app)
    client.headers.update({"X-Admin-Key": KEY})
    yield client
    app.dependency_overrides.clear()
    monkeypatch.delenv("ADMIN_KEY")
    get_settings.cache_clear()


def _variant_id(client, model, storage):
    product = next(p for p in client.get("/catalogue").json() if p["model"] == model)
    return next(v["id"] for v in product["variants"] if v["storage_gb"] == storage)


# --- matching --------------------------------------------------------------


def test_catalogue_patterns_match_new_models_and_reject_lookalikes():
    pats = build_patterns([("Google", "Pixel 10"), ("OnePlus", "OnePlus 15")])
    assert parse_title("Google Pixel 10 (12GB RAM, 256GB Storage)", pats).model == "Pixel 10"
    assert parse_title("Google Pixel 10 Pro (256GB)", pats).model == "Pixel 10 Pro"
    assert parse_title("Google Pixel 10a (128GB)", pats).model is None
    assert parse_title("OnePlus 15R (12GB RAM, 256GB)", pats).model is None
    assert parse_title("Samsung Pixel 10 (256GB)", pats).brand != "Google"


def test_seed_lookalikes_still_named_precisely():
    assert parse_title("Samsung Galaxy S25 FE (Navy, 256 GB)").model == "Galaxy S25 FE"
    assert parse_title("Samsung Galaxy S25+ (Navy, 256GB)").model == "Galaxy S25+"


# --- confidence score --------------------------------------------------------


def _score(**kw):
    base = dict(
        reading_status=ReadingStatus.ACCEPTED,
        brand_in_title=True,
        variant_ram_gb=None,
        title_ram_gb=None,
        page_confirmed=True,
        price=80000,
    )
    base.update(kw)
    return assess_listing(**base)


def test_confident_match_is_auto_approved():
    a = _score(peer_prices=[79000, 81000])
    assert a.status == ListingMatch.AUTO_APPROVED and a.score >= AUTO_APPROVE_SCORE


def test_price_far_from_other_stores_goes_to_review():
    a = _score(price=15000, peer_prices=[79000, 81000])
    assert a.status == ListingMatch.PENDING_REVIEW
    assert any("away from" in r for r in a.reasons)


def test_search_card_only_without_peers_goes_to_review():
    assert _score(page_confirmed=False, brand_in_title=False).status == ListingMatch.PENDING_REVIEW


def test_validation_rejection_rejects_listing():
    a = _score(reading_status=ReadingStatus.REJECTED, validation_reasons=["accessory"])
    assert a.status == ListingMatch.REJECTED


# --- admin API -----------------------------------------------------------------


def test_admin_api_fails_closed_without_key(db, monkeypatch):
    monkeypatch.delenv("ADMIN_KEY", raising=False)
    get_settings.cache_clear()
    assert TestClient(app).get("/admin/check").status_code == 503
    monkeypatch.setenv("ADMIN_KEY", KEY)
    get_settings.cache_clear()
    bad = TestClient(app).get("/admin/check", headers={"X-Admin-Key": "wrong"})
    assert bad.status_code == 401
    get_settings.cache_clear()


def test_add_product_validates_input(admin):
    r = admin.post(
        "/admin/products", json={"brand": "Google", "model": "Pixel 10", "storages_gb": []}
    )
    assert r.status_code == 422
    r = admin.post(
        "/admin/products", json={"brand": "Google", "model": "Pixel 10", "storages_gb": [99999]}
    )
    assert r.status_code == 422


def test_add_product_discovers_scores_and_reviews(admin):
    r = admin.post(
        "/admin/products",
        json={"brand": "Google", "model": "Google Pixel 10", "storages_gb": [128, 256]},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["model"] == "Pixel 10" and body["created"] is True  # brand prefix dropped

    # Background discovery ran (TestClient runs background tasks) -> catalogue status
    product = next(p for p in admin.get("/catalogue").json() if p["model"] == "Pixel 10")
    assert product["discovery_state"] == "done", product
    vid = _variant_id(admin, "Pixel 10", 256)

    # Amazon's real phone is live; the Pro look-alike and the case never are.
    rows = admin.get("/compare", params={"variant_id": vid}).json()
    assert [(r["store"], r["price"]) for r in rows] == [(AMAZON, 79999)]
    assert rows[0]["store_website"] == "amazon.in"

    # Flipkart's suspiciously cheap listing waits for review (hidden meanwhile).
    queue = admin.get("/admin/review").json()
    assert [(q["store"], q["price"]) for q in queue] == [(FLIPKART, 15000)]
    coverage = {
        c["store"]: c["reason"]
        for c in admin.get("/compare/coverage", params={"variant_id": vid}).json()
    }
    assert coverage[FLIPKART] == "in_review"
    assert AMAZON not in coverage

    # Admin approves it -> shown; rejected accessory listing stays hidden.
    assert (
        admin.post(f"/admin/listings/{queue[0]['id']}/approve").json()["match_status"] == "approved"
    )
    stores = [r["store"] for r in admin.get("/compare", params={"variant_id": vid}).json()]
    assert sorted(stores) == [AMAZON, FLIPKART]
    statuses = {
        i["product_url"]: i["match_status"]
        for i in admin.get(f"/admin/products/{body['id']}/listings").json()
    }
    assert statuses["https://a/3"] == "rejected"

    # A second search never re-fetches the rejected page.
    again = admin.post(f"/admin/products/{body['id']}/discover")
    assert again.status_code == 202
    listed = admin.get("/admin/products").json()
    pixel = next(p for p in listed if p["model"] == "Pixel 10")
    assert pixel["listings"]["rejected"] == 1 and pixel["discovery_state"] == "done"


# --- refresh re-verification ---------------------------------------------------


class ChangedPage:
    store_name = AMAZON

    def search(self, query):
        return []

    def fetch_product(self, url):
        # The store now shows the 128GB model at this URL.
        return _ex("Google Pixel 10 (Obsidian, 12GB RAM, 128GB Storage)", url, 69999)


def test_refresh_sends_changed_page_to_review_and_skips_unverified(admin, db):
    admin.post(
        "/admin/products", json={"brand": "Google", "model": "Pixel 10", "storages_gb": [128, 256]}
    )
    vid = _variant_id(admin, "Pixel 10", 256)
    live = db.query(Listing).filter_by(variant_id=vid, product_url="https://a/1").one()
    pending_before = db.query(Listing).filter_by(match_status=ListingMatch.PENDING_REVIEW).count()

    summary = RefreshService(
        db, {AMAZON: ChangedPage(), FLIPKART: FakeFlipkart()}
    ).refresh_listings()
    db.refresh(live)
    assert live.match_status == ListingMatch.PENDING_REVIEW
    assert "different product" in live.match_reasons
    assert summary["needs_review"] == 1
    # Flipkart's pending listing was not refreshed at all.
    assert summary["refreshed"] == 0
    assert (
        db.query(Listing).filter_by(match_status=ListingMatch.PENDING_REVIEW).count()
        == pending_before + 1
    )
