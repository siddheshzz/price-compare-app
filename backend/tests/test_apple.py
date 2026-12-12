"""Apple India adapter tests.

test_saved_real_buy_page_variants: SAVED REAL RESPONSE tested (variant JSON
segment captured 2026-12-11 from apple.com/in/shop/buy-iphone/iphone-18-pro).
Prices asserted here are fixture values from that capture.
"""

import os
from pathlib import Path

from app.adapters.apple import parse_buy_page
from app.domain.constants import SourceType, StoreName

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def test_saved_real_buy_page_variants():
    html = Path(FIXTURES, "apple_iphone18pro_variants.html").read_text()
    variants = parse_buy_page(html)
    assert len(variants) == 32  # Pro + Pro Max x 4 storages x 4 colours

    pro_256 = [v for v in variants if v.title == "iPhone 18 Pro 256GB Silver"]
    assert len(pro_256) == 1
    assert pro_256[0].price == 164900 and pro_256[0].source == SourceType.HTML
    assert pro_256[0].colour == "Silver"
    assert pro_256[0].seller == StoreName.APPLE_INDIA
    assert pro_256[0].external_product_id  # sku present

    max256 = [v for v in variants if v.title == "iPhone 18 Pro Max 256GB Silver"]
    assert max256[0].price == 179900
    # Look-alike guard at the data layer: Pro and Pro Max have distinct prices.
    assert pro_256[0].price != max256[0].price
    assert all(v.mrp is None for v in variants)  # Apple shows no struck MRP
