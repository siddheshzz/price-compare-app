"""Tata CLiQ — search BFF JSON API (source=SourceType.PUBLIC_API).

Evidence (browser spike 2026-12-11): the site search calls
GET https://searchbff.tatacliq.com/products/mpl/search?searchText=<q>:relevance:inStockFlag:true&channel=WEB
Verified callable with plain httpx. Items carry
price.sellingPrice.doubleValue / price.mrpPrice.doubleValue, inStockFlag
and productId; canonical product URL /p-<productId> (verified HTTP 200).
Honest limitation: Tata CLiQ is fashion-first — phone queries currently
return mostly accessories (rejected by domain validation), so this adapter
exists but yields few catalogue matches today.
"""

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, fetch_json

BASE = "https://www.tatacliq.com"
SEARCH_API_URL = "https://searchbff.tatacliq.com/products/mpl/search"


def _price_value(price_obj, key):
    try:
        return int(round(float(price_obj[key]["doubleValue"])))
    except (KeyError, TypeError, ValueError):
        return None


def parse_search_json(data: dict) -> list[Extraction]:
    items = (data or {}).get("searchresult") or []
    out = []
    for it in items:
        price_obj = it.get("price") or {}
        pid = it.get("productId") or ""
        out.append(
            Extraction(
                title=it.get("productname") or "",
                price=_price_value(price_obj, "sellingPrice"),
                mrp=_price_value(price_obj, "mrpPrice"),
                in_stock=bool(it.get("inStockFlag")) if "inStockFlag" in it else None,
                seller=it.get("brandname") or StoreName.TATA_CLIQ,
                source=SourceType.PUBLIC_API,
                product_url=f"{BASE}/p-{pid}" if pid else BASE,
                external_product_id=pid or None,
            )
        )
    return out


def _search_with(fetch, query: str) -> list[Extraction]:
    data = fetch(
        SEARCH_API_URL,
        params={"searchText": f"{query}:relevance:inStockFlag:true", "channel": "WEB"},
    )
    return parse_search_json(data)


def fetch_search(query: str) -> list[Extraction]:
    return _search_with(fetch_json, query)


class TataCliqAdapter:
    """Implements ports.RetailerAdapter for Tata CLiQ (search BFF API)."""

    store_name = StoreName.TATA_CLIQ

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        return _search_with(self._http.fetch_json, query)

    def fetch_product(self, url: str) -> Extraction:
        import re

        m = re.search(r"p-(MP\w+)", url)
        if m:
            for e in self.search(m.group(1)):
                if e.external_product_id == m.group(1):
                    return e
        return Extraction(title="", price=None, source=SourceType.PUBLIC_API, product_url=url)
