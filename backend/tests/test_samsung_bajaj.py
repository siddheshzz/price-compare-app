"""Saved-real-response parser tests for Samsung (browser-rendered fixtures
captured 2026-12-11 via Playwright) and Bajaj Electronics (live card)."""

import os
from pathlib import Path

from app.adapters.bajaj import parse_search_cards as bajaj_cards
from app.adapters.samsung import parse_product_html, parse_search_cards
from app.domain.constants import SourceType

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def test_samsung_saved_aisearch_cards():
    html = Path(FIXTURES, "samsung_aisearch_cards.html").read_text()
    cards = parse_search_cards(html)
    assert len(cards) == 3
    s25, ultra, renewed = cards
    assert s25.title == "Galaxy S25 (Navy, 128GB)"
    assert s25.price == 81499 and s25.mrp == 74999  # Samsung data: price > MRP (flagged downstream)
    assert s25.source == SourceType.BROWSER
    assert ultra.title == "Galaxy S25 Ultra (Titanium Gray, 256GB)"
    assert ultra.price == 129999 and ultra.mrp == 129999
    # Re-Newed listing is parsed but condition validation rejects it (see test_validation).
    assert "Re-Newed" in renewed.title


def test_samsung_saved_product_page():
    html = Path(FIXTURES, "samsung_s25_product_price.html").read_text()
    url = "https://www.samsung.com/in/smartphones/galaxy-s/galaxy-s25-navy-128gb-sm-s931bdbbins/"
    r = parse_product_html(html, url)
    assert r.title == "Galaxy S25 (Navy, 128GB)"
    assert r.price == 81499 and r.mrp == 74999


def test_bajaj_product_page_title_tag_format():
    # Synthetic HTML in the observed Bajaj PDP format (mock tested):
    # no <h1>, title in <title>, price follows the title text in the body.
    from app.adapters.bajaj import parse_product_html

    html = (
        "<html><head><title>Bajaj Electronics - "
        "Apple iPhone 18 Pro max (Glacier, 2 TB)</title></head>"
        "<body>Apple iPhone 18 Pro max (Glacier, 2 TB) Out of Stock "
        "₹ 3,29,900 Inclusive of all taxes</body></html>"
    )
    r = parse_product_html(
        html, "https://www.bajajelectronics.com/apple-iphone-18-pro-max-glacier-2-tb"
    )
    assert r.title == "Apple iPhone 18 Pro max (Glacier, 2 TB)"
    assert r.price == 329900 and r.in_stock is False


def test_bajaj_saved_real_card():
    html = Path(FIXTURES, "bajaj_iphone18promax_card.html").read_text()
    cards = bajaj_cards(f"<html><body>{html}</body></html>")
    assert len(cards) == 1
    assert cards[0].title == "Apple iPhone 18 Pro max (Glacier, 2 TB)"
    assert cards[0].price == 329900
    assert (
        cards[0].product_url
        == "https://www.bajajelectronics.com/apple-iphone-18-pro-max-glacier-2-tb"
    )
