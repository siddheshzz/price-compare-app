"""Girias adapter tests.

test_saved_real_search_card: SAVED REAL RESPONSE tested (card captured
2026-12-11 from giriasindia.com search). Note Girias prices vary between
fetches (pincode/dynamic) — the fixture is one observed capture.
Product-label test: synthetic HTML in the observed label format.
"""

import os
from pathlib import Path

from app.adapters.girias import parse_product_html, parse_search_cards
from app.domain.constants import SourceType, StoreName

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def test_saved_real_search_card():
    html = Path(FIXTURES, "girias_s25_256_search_card.html").read_text()
    cards = parse_search_cards(html)
    assert len(cards) == 1
    r = cards[0]
    assert "GALAXY S25 (12/256)" in r.title
    assert r.price == 91499  # observed in this capture; cash-back excluded
    assert r.source == SourceType.HTML
    assert r.external_product_id == "S931BC"
    assert r.product_url.startswith("https://www.giriasindia.com/product/")


SYNTHETIC_PRODUCT = """
<html><head><title>GALAXY S25 (12/256) (S931BC) - MOBILE PHONE - SAMSUNG | Girias</title></head>
<body>MRP Price: ₹ 90,999 Girias Price: ₹ 91,499
Get instant cash-back of ₹ 4,500</body></html>"""


def test_product_page_labelled_prices():
    # Synthetic HTML using the observed label format (mock tested).
    r = parse_product_html(SYNTHETIC_PRODUCT, "https://www.giriasindia.com/product/x")
    assert r.mrp == 90999 and r.price == 91499
    assert r.seller == StoreName.GIRIAS
    # price > MRP is preserved here and flagged by domain validation,
    # never silently displayed as a confirmed deal.
