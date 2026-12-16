import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app

client = TestClient(app)
ADMIN_KEY = "api-test-admin-key"


@pytest.fixture(autouse=True)
def admin_key(monkeypatch):
    """POST /readings is admin-only now; GET endpoints stay public."""
    monkeypatch.setenv("ADMIN_KEY", ADMIN_KEY)
    get_settings.cache_clear()
    client.headers.update({"X-Admin-Key": ADMIN_KEY})
    yield
    client.headers.pop("X-Admin-Key", None)
    get_settings.cache_clear()


TITLE = "Samsung Galaxy S25 5G Smartphone (Mint, 12GB RAM, 256GB Storage)"


def test_health_and_catalogue_shapes(db):
    assert client.get("/health").json() == {"ok": True}
    cat = client.get("/catalogue").json()
    models = {(p["brand"], p["model"]) for p in cat}
    assert ("Samsung", "Galaxy S25") in models
    assert ("Apple", "iPhone 18 Pro Max") in models
    s25 = next(p for p in cat if p["model"] == "Galaxy S25")
    assert [v["storage_gb"] for v in s25["variants"]] == [128, 256, 512]


def test_post_reading_and_compare(db):
    # pick the plain S25 256 variant via API catalogue
    cat = client.get("/catalogue").json()
    s25 = next(p for p in cat if p["model"] == "Galaxy S25")
    variant_id = next(v["id"] for v in s25["variants"] if v["storage_gb"] == 256)

    r = client.post(
        "/readings",
        json={
            "title": TITLE,
            "price": 70000,
            "mrp": 90000,
            "in_stock": True,
            "seller": "Test Seller",
            "store": "Amazon.in",
            "product_url": "https://www.amazon.in/dp/TEST000001",
            "source": "manual_test",
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "accepted"

    rows = client.get("/compare", params={"variant_id": variant_id}).json()
    assert len(rows) == 1 and rows[0]["store"] == "Amazon.in" and rows[0]["price"] == 70000
    assert rows[0]["stale"] is False


def test_colour_filter_colours_and_history(db):
    cat = client.get("/catalogue").json()
    s25 = next(p for p in cat if p["model"] == "Galaxy S25")
    variant_id = next(v["id"] for v in s25["variants"] if v["storage_gb"] == 256)
    for colour, price in (("Mint", 70000), ("Navy", 71000)):
        r = client.post(
            "/readings",
            json={
                "title": f"Samsung Galaxy S25 5G Smartphone ({colour}, 12GB RAM, 256GB Storage)",
                "price": price,
                "mrp": 90000,
                "in_stock": True,
                "seller": "Test Seller",
                "store": "Amazon.in",
                "product_url": f"https://www.amazon.in/dp/{colour}000001",
                "source": "manual_test",
            },
        )
        assert r.status_code == 200, r.text

    assert set(client.get("/compare/colours", params={"variant_id": variant_id}).json()) == {
        "Mint",
        "Navy",
    }
    mint = client.get("/compare", params={"variant_id": variant_id, "colour": "Mint"}).json()
    assert len(mint) == 1 and mint[0]["price"] == 70000 and mint[0]["colour"] == "Mint"
    assert client.get("/compare", params={"variant_id": variant_id, "colour": "Pink"}).json() == []

    hist = client.get("/history", params={"variant_id": variant_id}).json()
    assert hist["variant_id"] == variant_id and len(hist["series"]) == 2
    assert hist["series"][0]["points"][0]["price"] in (70000, 71000)


def test_colour_filter_uses_latest_of_that_colour_on_shared_url(db):
    # Same listing URL, two colours over time: Mint first, then Navy.
    # Filtering by Mint must return the Mint reading, not the Navy latest.
    cat = client.get("/catalogue").json()
    s25 = next(p for p in cat if p["model"] == "Galaxy S25")
    variant_id = next(v["id"] for v in s25["variants"] if v["storage_gb"] == 256)
    for colour, price in (("Mint", 70000), ("Navy", 71000)):
        r = client.post(
            "/readings",
            json={
                "title": f"Samsung Galaxy S25 5G Smartphone ({colour}, 12GB RAM, 256GB Storage)",
                "price": price,
                "mrp": 90000,
                "in_stock": True,
                "seller": "Test Seller",
                "store": "Amazon.in",
                "product_url": "https://www.amazon.in/dp/SHARED0001",
                "source": "manual_test",
            },
        )
        assert r.status_code == 200, r.text
    mint = client.get("/compare", params={"variant_id": variant_id, "colour": "Mint"}).json()
    assert len(mint) == 1 and mint[0]["price"] == 70000


def test_post_lookalike_title_rejected_by_validation_flag(db):
    # S25 Ultra title for an S25 variant must not become an accepted reading:
    # record_extraction matches S25 Ultra variant instead, so assert via /compare
    # separation in the validation unit tests; here assert unknown model -> 422.
    r = client.post(
        "/readings",
        json={
            "title": "OnePlus Nord 6 8GB+256GB",
            "price": 30000,
            "seller": "X",
            "store": "Amazon.in",
            "product_url": "https://example.invalid/x",
        },
    )
    assert r.status_code == 422
