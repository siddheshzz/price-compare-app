"""Vijay Sales — Unbxd search JSON API (source=SourceType.PUBLIC_API).

Evidence (browser spike 2026-12-11): the real /search-listing page calls
GET https://mdm.vijaysales.com/web/api/search/unbxd-search/v1?q=…&page=1&rows=30&filter=&stats=price
(observed in DevTools-equivalent network capture; the apiKey is applied
server-side by their proxy — our call needs only a Referer header).
Verified callable with plain httpx. Response products carry
title/vsp(selling)/mrp/sku/productUrl. Note: Galaxy S25 / OnePlus 15 phones
are not in Vijay's index (only accessories) — accessories are rejected by
domain validation; iPhone 18 Pro variants are listed with real prices.
"""

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, fetch_json

BASE = "https://www.vijaysales.com"
SEARCH_API_URL = "https://mdm.vijaysales.com/web/api/search/unbxd-search/v1"
SEARCH_PAGE_URL = "https://www.vijaysales.com/search-listing"


def _int(v):
    try:
        return int(round(float(v))) if v is not None else None
    except (TypeError, ValueError):
        return None


def parse_search_json(data: dict) -> list[Extraction]:
    products = ((data or {}).get("response") or {}).get("products") or []
    out = []
    for p in products:
        price = _int(p.get("vsp") or p.get("price"))
        mrp = _int(p.get("mrp"))
        if mrp is not None and mrp <= 0:
            mrp = None
        out.append(
            Extraction(
                title=p.get("title") or "",
                price=price,
                mrp=mrp,
                in_stock=True if str(p.get("isEcomEnable", "")).lower() == "yes" else None,
                seller=StoreName.VIJAY_SALES,
                source=SourceType.PUBLIC_API,
                product_url=p.get("productUrl") or "",
                external_product_id=p.get("sku"),
            )
        )
    return out


def _search_with(fetch, query: str) -> list[Extraction]:
    data = fetch(
        SEARCH_API_URL,
        params={"q": query, "page": 1, "rows": 30, "filter": "", "stats": "price"},
        headers={"Referer": SEARCH_PAGE_URL},
    )
    return parse_search_json(data)


def fetch_search(query: str) -> list[Extraction]:
    return _search_with(fetch_json, query)


def _by_sku(extractions: list[Extraction], sku: str | None) -> Extraction | None:
    return next((e for e in extractions if e.external_product_id == sku), None)


def _sku_from_url(url: str) -> str | None:
    import re

    m = re.search(r"/p/(?:[^/]+/)?(\d+)/", url)
    return m.group(1) if m else None


class VijaySalesAdapter:
    """Implements ports.RetailerAdapter for Vijay Sales (Unbxd API)."""

    store_name = StoreName.VIJAY_SALES

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        return _search_with(self._http.fetch_json, query)

    def fetch_product(self, url: str) -> Extraction:
        sku = _sku_from_url(url)
        if sku:
            found = _by_sku(self.search(sku), sku)
            if found:
                return found
        return Extraction(title="", price=None, source=SourceType.PUBLIC_API, product_url=url)
