"""Apple India — embedded variant JSON on the buy page (source=SourceType.HTML).

Evidence (2026-12-11, docs/VENDOR-RESEARCH.md): /in/shop/buy-iphone links to
/in/shop/buy-iphone/iphone-18-pro (200). That single page embeds all
iPhone 18 Pro + Pro Max variants as JSON objects
{sku, partNumber, price.fullPrice, name} — no separate API was observed or
is claimed. Prices are Apple's GST-inclusive selling prices; no struck MRP
is shown, so mrp=None honestly. "up to ₹7000 instant cashback" footnotes are
conditional and excluded.
"""

import re
from urllib.parse import quote

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, fetch_html

BASE = "https://www.apple.com"
BUY_PAGE_PATH = "/in/shop/buy-iphone/iphone-18-pro"
BUY_PAGE_URL = BASE + BUY_PAGE_PATH
_VARIANT_RE = re.compile(
    r'"sku":"([^"]+)","partNumber":"([^"]+)","price":\{"fullPrice":([\d.]+)\}'
    r',"category":"iphone","name":"([^"]+)"'
)


def _clean(s) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip()


def parse_buy_page(html: str, url: str = BUY_PAGE_URL) -> list[Extraction]:
    out = []
    for m in _VARIANT_RE.finditer(html):
        sku, _part, price, name = m.groups()
        colour_m = re.search(r"\b\d+\s*(?:GB|TB)\s+(.+)$", _clean(name))
        out.append(
            Extraction(
                title=_clean(name),
                price=int(round(float(price))),
                mrp=None,
                in_stock=True,
                seller=StoreName.APPLE_INDIA,
                colour=colour_m.group(1).strip() if colour_m else None,
                source=SourceType.HTML,
                product_url=url,
                external_product_id=sku,
            )
        )
    return out


def search_url(query: str) -> str:
    # Apple search is JS-driven; discovery for our catalogue models uses the
    # observed buy page, which links from /in/shop/buy-iphone.
    return f"{BASE}/in/search/{quote(query)}"


def fetch_search(query: str) -> list[Extraction]:
    if "iphone 18 pro" not in _clean(query).lower():
        return []
    return parse_buy_page(fetch_html(BUY_PAGE_URL), BUY_PAGE_URL)


def fetch_product(url: str) -> Extraction:
    variants = parse_buy_page(fetch_html(url), url)
    if variants:
        return variants[0]
    return Extraction(title="", price=None, source=SourceType.HTML, product_url=url)


class AppleAdapter:
    """Implements ports.RetailerAdapter (+ optional fetch_all) for Apple India."""

    store_name = StoreName.APPLE_INDIA

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        if "iphone 18 pro" not in _clean(query).lower():
            return []
        return parse_buy_page(self._http.fetch_html(BUY_PAGE_URL), BUY_PAGE_URL)

    def fetch_all(self, url: str) -> list[Extraction]:
        return parse_buy_page(self._http.fetch_html(url), url)

    def fetch_product(self, url: str) -> Extraction:
        variants = self.fetch_all(url)
        return (
            variants[0]
            if variants
            else Extraction(title="", price=None, source=SourceType.HTML, product_url=url)
        )
