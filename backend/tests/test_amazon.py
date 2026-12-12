"""Amazon parser tests.

test_saved_real_search_card: SAVED REAL RESPONSE tested (fixture captured
2026-12-11 from amazon.in search, see docs/FEASIBILITY.md).
test_product_page_parser_synthetic_html: mock/synthetic HTML only — does NOT
prove the live site works.
"""

import os
from pathlib import Path

from app.domain.constants import SourceType
from app.retailers.amazon import parse_product_html, parse_search_cards

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def test_saved_real_search_card():
    html = Path(FIXTURES, "amazon_s25_256_search_card.html").read_text()
    results = parse_search_cards(html)
    assert len(results) == 1
    r = results[0]
    assert "Galaxy S25" in r.title and "256GB" in r.title and "Mint" in r.title
    assert r.price == 62899  # observed 2026-12-11, fixture value
    assert r.mrp == 114999
    assert r.external_product_id == "B0DSKKGS1Y"
    assert "/dp/B0DSKKGS1Y" in r.product_url
    assert r.source == SourceType.HTML


SYNTHETIC_PRODUCT = """
<html><body>
<span id="productTitle">Samsung Galaxy S25 5G (Navy, 12GB RAM, 256GB Storage)</span>
<div id="corePrice_feature_div">
<span class="a-price"><span class="a-offscreen">₹70,150.00</span></span>
<span class="a-text-price"><span class="a-offscreen">₹91,499</span></span></div>
<div id="availability"> In stock </div>
<a id="sellerProfileTriggerId">Sold by RetailerX</a>
</body></html>"""


def test_tiny_throttle_response_is_blocked(monkeypatch):
    # Amazon answers bursts with a ~2KB interstitial (no captcha text).
    # The adapter must surface that as blocked, not as "0 products".
    import app.adapters.amazon as amazon_module
    from app.ports.retailers import RetailerBlocked

    monkeypatch.setattr(amazon_module, "fetch_html", lambda url: "<html>throttled</html>")
    try:
        amazon_module.fetch_search("Samsung Galaxy S25 512GB")
        raise AssertionError("expected RetailerBlocked")
    except RetailerBlocked:
        pass


def test_product_page_parser_synthetic_html():
    r = parse_product_html(SYNTHETIC_PRODUCT, "https://www.amazon.in/dp/B0TEST0001")
    assert r.price == 70150 and r.mrp == 91499
    assert r.in_stock is True and r.seller == "RetailerX"
    assert r.external_product_id == "B0TEST0001"
