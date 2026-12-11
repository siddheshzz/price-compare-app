"""Flipkart parser tests.

test_saved_real_jsonld: SAVED REAL RESPONSE tested (JSON-LD captured
2026-12-11, see docs/FEASIBILITY.md) wrapped in minimal synthetic HTML.
Search-card test: synthetic HTML only.
"""

import json
import os
from pathlib import Path

from app.retailers.flipkart import parse_product_html, parse_search_cards

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")
URL = "https://www.flipkart.com/samsung-galaxy-s25-5g-snapdragon-navy-256-gb/p/itm21a6fef66d537?pid=MOBHQCH6WUTZHHBH"


def test_saved_real_jsonld_price_is_base_price_not_mrp():
    # Correction to the M0 note: JSON-LD offers.price (91499) is the visible
    # base selling price for the 256GB variant (variant card: MRP 1,14,999
    # struck, ₹91,499 selling; ₹81,499 was the *128GB* variant card).
    jsonld = Path(FIXTURES, "flipkart_s25_256_product.jsonld.json").read_text()
    data = json.loads(jsonld)
    assert data[0]["offers"]["price"] == 91499
    html = f"""<html><body>
      <h1>Samsung Galaxy S25 5G Snapdragon (Navy, 256 GB) (12 GB RAM)</h1>
      <span>Seller: Truenet Commerce</span>
      <script type="application/ld+json">{jsonld}</script></body></html>"""
    r = parse_product_html(html, URL)
    assert r.price == 91499 and r.in_stock is True
    assert r.seller == "Truenet Commerce"
    assert r.external_product_id == "MOBHQCH6WUTZHHBH"
    assert "256 GB" in r.title and "Navy" in r.title


def test_search_cards_synthetic_dedupes_by_pid():
    html = """
    <a href="/samsung-galaxy-s25-5g-navy-256-gb/p/itmAAA?pid=MOB111&lid=X">
      Add to Compare Samsung Galaxy S25 5G (Navy, 256 GB) 12 GB RAM</a>
    <a href="/samsung-galaxy-s25-5g-navy-256-gb/p/itmAAA?pid=MOB111&lid=Y">
      Samsung Galaxy S25 5G (Navy, 256 GB)</a>"""
    cards = parse_search_cards(html)
    assert len(cards) == 1 and cards[0].external_product_id == "MOB111"
    assert cards[0].product_url.endswith("?pid=MOB111") and cards[0].price is None
