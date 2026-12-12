"""DiscoveryService tests with a fake adapter (no network).

Covers the colour-aware dedupe: same variant + same URL + same price but
different colours must be recorded as separate readings (Apple-style
shared buy-page URLs).
"""

from app.application.discovery_service import DiscoveryService
from app.domain.extraction import Extraction


class FakeAdapter:
    store_name = "Amazon.in"

    def search(self, query):
        base = dict(
            price=70000,
            mrp=90000,
            in_stock=True,
            seller="Fake Seller",
            source="html",
            product_url="https://example.invalid/shared",
        )
        return [
            Extraction(
                title="Samsung Galaxy S25 (Mint, 12GB RAM, 256GB Storage)",
                colour="Mint",
                **base,
            ),
            Extraction(
                title="Samsung Galaxy S25 (Navy, 12GB RAM, 256GB Storage)",
                colour="Navy",
                **base,
            ),
        ]

    def fetch_product(self, url):
        return Extraction(title="", product_url=url)


def test_discovery_dedupes_by_colour(db):
    svc = DiscoveryService(db, {"Amazon.in": FakeAdapter()})
    summary = svc.discover("Amazon.in", "Galaxy S25", fetch_products=True)
    assert summary["saved"] == 2
