"""Saved-real-response parser tests for the API/SSR vendor adapters.

Fixtures captured 2026-12-11 from each vendor's observed search endpoint
(see docs/VENDOR-RESEARCH.md). Values asserted are fixture values.
"""

import json
import os
from pathlib import Path

from app.adapters.oneplus import parse_goods_json
from app.adapters.poorvika import parse_next_data
from app.adapters.sangeetha import parse_search_json as sangeetha_parse
from app.adapters.tatacliq import parse_search_json as tata_parse
from app.adapters.vijaysales import parse_search_json as vijay_parse
from app.domain.constants import SourceType

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _load(name):
    return json.loads(Path(FIXTURES, name).read_text())


def test_vijaysales_unbxd_saved_response():
    items = vijay_parse(_load("vijaysales_iphone18pro_search.json"))
    assert len(items) == 6
    first = items[0]
    assert first.title == "Apple iPhone 18 Pro (256GB Storage, Burgundy)"
    assert first.price == 164900 and first.mrp == 164900
    assert first.source == SourceType.PUBLIC_API
    assert first.product_url.startswith("https://www.vijaysales.com/p/")
    assert first.external_product_id == "260978"


def test_oneplus_goods_saved_response():
    items = parse_goods_json(_load("oneplus15_goods.json"))
    assert len(items) == 5  # OnePlus 15 SKUs in the page-1 fixture entry
    sand256 = [e for e in items if e.title.startswith("OnePlus 15") and "256 GB" in e.title][0]
    assert sand256.price == 85999 and sand256.mrp == 89999  # nowPrice / originalPrice
    assert sand256.source == SourceType.PUBLIC_API
    assert sand256.product_url == "https://www.oneplus.in/oneplus-15"


def test_sangeetha_saved_response():
    items = sangeetha_parse(_load("sangeetha_iphone18pro_search.json"))
    assert len(items) == 4
    ip = [e for e in items if "512GB" in e.title][0]
    assert ip.price == 184900 and ip.mrp == 189900
    assert ip.product_url.startswith("https://www.sangeetha.com/product-details/")
    assert ip.product_url.endswith("/21280")


def test_tatacliq_saved_response():
    items = tata_parse(_load("tatacliq_s25_search.json"))
    assert len(items) == 3
    assert items[0].price == 1490 and items[0].mrp == 1990
    assert items[0].product_url.startswith("https://www.tatacliq.com/p-MP")
    assert items[0].source == SourceType.PUBLIC_API


def test_poorvika_saved_next_data():
    fixture = Path(FIXTURES, "poorvika_s25_search.json").read_text()
    html = (
        '<html><body><script id="__NEXT_DATA__" type="application/json">'
        f"{fixture}</script></body></html>"
    )
    items = parse_next_data(html)
    assert len(items) == 6
    assert items[0].title.startswith("Samsung Galaxy S25 FE")
    assert items[0].price == 65999 and items[0].mrp == 65999
    assert items[0].product_url.endswith("/p") and items[0].source == SourceType.HTML
