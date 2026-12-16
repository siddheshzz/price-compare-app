"""RAM/storage variants found at stores, user requests that auto-add phones
after N distinct people, rate limits, and admin-only write endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_registry
from app.api.ratelimit import limiter
from app.config import get_settings
from app.domain.extraction import Extraction
from app.domain.query_parse import parse_product_query
from app.main import app
from app.models import Product, ProductRequest, Variant

KEY = "variants-admin-key"


def _ex(title, url, price):
    return Extraction(
        title=title, price=price, mrp=None, in_stock=True, seller="S", product_url=url
    )


class SizesStore:
    """Sells Pixel 10 in sizes the admin did not add, plus junk."""

    store_name = "Amazon.in"
    pages = {
        "u1": _ex("Google Pixel 10 (Obsidian, 12GB RAM, 256GB Storage)", "u1", 79999),
        "u2": _ex("Google Pixel 10 (Obsidian, 16GB RAM, 512GB Storage)", "u2", 99999),
        "u3": _ex("Google Pixel 10 Renewed (12GB RAM, 128GB Storage)", "u3", 40000),
        "u4": _ex("Tempered glass for Google Pixel 10 (64GB)", "u4", 499),
    }

    def search(self, query):
        return list(self.pages.values())

    def fetch_product(self, url):
        return self.pages[url]


@pytest.fixture()
def api(db, monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", KEY)
    monkeypatch.setenv("REQUEST_THRESHOLD", "3")
    get_settings.cache_clear()
    limiter.reset()
    app.dependency_overrides[get_registry] = lambda: {"Amazon.in": SizesStore()}
    yield TestClient(app)
    app.dependency_overrides.clear()
    limiter.reset()
    get_settings.cache_clear()


def _sizes(db, model):
    p = db.query(Product).filter_by(model=model).one()
    return sorted((v.storage_gb, v.ram_gb) for v in db.query(Variant).filter_by(product_id=p.id))


def test_discovery_adds_sizes_stores_sell_but_not_junk(api, db):
    r = api.post(
        "/admin/products",
        headers={"X-Admin-Key": KEY},
        json={
            "brand": "Google",
            "model": "Pixel 10",
            "variants": [{"storage_gb": 256, "ram_gb": 12}],
        },
    )
    assert r.status_code == 201, r.text
    # 16+512 was found at a store -> added; renewed 128 and the 64GB "glass" were not.
    assert _sizes(db, "Pixel 10") == [(256, 12), (512, 16)]
    cat = next(p for p in api.get("/catalogue").json() if p["model"] == "Pixel 10")
    v512 = next(v["id"] for v in cat["variants"] if v["storage_gb"] == 512)
    rows = api.get("/compare", params={"variant_id": v512}).json()
    assert [(row["store"], row["price"]) for row in rows] == [("Amazon.in", 99999)]


def test_title_without_ram_is_ambiguous_when_two_ram_sizes_exist(api, db):
    from app.application.price_service import PriceService

    api.post(
        "/admin/products",
        headers={"X-Admin-Key": KEY},
        json={
            "brand": "Google",
            "model": "Pixel 10",
            "variants": [{"storage_gb": 256, "ram_gb": 8}, {"storage_gb": 256, "ram_gb": 12}],
        },
    )
    svc = PriceService(db)
    assert svc.variant_for_title("Google Pixel 10 (256GB)") is None
    assert svc.variant_for_title("Google Pixel 10 (12GB RAM, 256GB)").ram_gb == 12


def test_query_parsing():
    q = parse_product_query("pixel 10 12gb 256gb")
    assert (q.brand, q.model, q.ram_gb, q.storage_gb) == ("Google", "Pixel 10", 12, 256)
    assert parse_product_query("best phone").key is None
    q = parse_product_query("pixel 10 16gb")  # small sizes mean RAM
    assert (q.ram_gb, q.storage_gb) == (16, None)


def _ask(api, ip, query="Google Pixel 10 Pro 16/512"):
    return api.post(
        "/requests", json={"query": query}, headers={"X-Forwarded-For": f"1.2.3.4, {ip}"}
    )


def test_three_different_people_auto_add_the_phone(api, db):
    first = _ask(api, "10.0.0.1").json()
    assert (
        first["status"] == "recorded" and first["count"] == 1 and first["model"] == "Pixel 10 Pro"
    )
    # Same person again does not count twice.
    assert _ask(api, "10.0.0.1").json()["status"] == "already_requested"
    assert _ask(api, "10.0.0.2").json()["count"] == 2
    third = _ask(api, "10.0.0.3").json()
    assert third["status"] == "added" and third["count"] == 3
    assert _sizes(db, "Pixel 10 Pro") == [(512, 16)]
    product = db.query(Product).filter_by(model="Pixel 10 Pro").one()
    assert product.source == "user_request"
    assert db.query(ProductRequest).filter(ProductRequest.product_id.is_(None)).count() == 0
    # No raw IPs are stored.
    assert all("10.0.0" not in r.requester for r in db.query(ProductRequest))
    # Now it exists.
    assert _ask(api, "10.0.0.9").json()["status"] == "exists"


def test_unparseable_request_and_rate_limit(api):
    assert _ask(api, "10.0.0.5", "best phone ever").status_code == 422
    codes = [_ask(api, "10.0.0.6", f"Vivo X{200 + i}").status_code for i in range(11)]
    assert codes[:10] == [200] * 10 and codes[10] == 429


def test_write_endpoints_need_admin_key(api):
    body = {
        "title": "Samsung Galaxy S25 (Mint, 12GB RAM, 256GB Storage)",
        "price": 1,
        "store": "Amazon.in",
    }
    assert api.post("/readings", json=body).status_code == 401
    assert api.post("/discover/Flipkart", json={"query": "x"}).status_code == 401
    assert api.post("/automate/refresh-now").status_code == 401
    assert api.get("/catalogue").status_code == 200  # reads stay public
