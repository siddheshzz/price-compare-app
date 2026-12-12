"""OnePlus India — mallapi category goods JSON API (source=SourceType.PUBLIC_API).

Evidence (browser spike 2026-12-11): https://www.oneplus.in/store/phone calls
POST https://mallapi.oneplus.in/v2/api/rest/mallweb/category/goods/fetch with
{settleChannel:3, storeViewCode:"in", categoryCode:"CAT00005010", …}.
Verified callable with plain httpx (Referer header). Each product's skuList
carries skuName (…12 GB RAM 256 GB ROM <Colour>…), nowPrice (selling),
originalPrice (MRP), hasStock and skuCode.
"""

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, post_json

BASE = "https://www.oneplus.in"
GOODS_API_URL = "https://mallapi.oneplus.in/v2/api/rest/mallweb/category/goods/fetch"
CATEGORY_CODE_PHONES = "CAT00005010"  # observed for /store/phone in the spike
_HEADERS = {"Referer": "https://www.oneplus.in/store/phone", "Content-Type": "application/json"}


def _int(v):
    try:
        return int(round(float(v))) if v is not None else None
    except (TypeError, ValueError):
        return None


def parse_goods_json(data: dict) -> list[Extraction]:
    products = ((data or {}).get("data") or {}).get("productList") or []
    out = []
    for product in products:
        url = product.get("productDetailUrl") or ""
        if url.startswith("/"):
            url = BASE + url
        for sku in product.get("skuList") or []:
            out.append(
                Extraction(
                    title=sku.get("skuName") or product.get("productName") or "",
                    price=_int(sku.get("nowPrice") or sku.get("salePrice")),
                    mrp=_int(sku.get("originalPrice")),
                    in_stock=bool(sku.get("hasStock")) if "hasStock" in sku else None,
                    seller=StoreName.ONEPLUS_INDIA,
                    colour=(sku.get("color") or {}).get("optLabel"),
                    source=SourceType.PUBLIC_API,
                    product_url=url,
                    external_product_id=sku.get("skuCode"),
                )
            )
    return out


def _fetch_page(fetch, page: int) -> list[Extraction]:
    data = fetch(
        GOODS_API_URL,
        {
            "settleChannel": 3,
            "storeViewCode": "in",
            "filterGroupQueryList": [],
            "categoryCode": CATEGORY_CODE_PHONES,
            "sortOption": "LATEST",
            "sceneType": 1,
            "pageSize": 12,
            "currentPage": page,
        },
        headers=_HEADERS,
    )
    return parse_goods_json(data)


def _model_key(title: str) -> str:
    """skuName 'OnePlus 15 CPH2745 India …' -> 'oneplus 15'."""
    return title.lower().split(" cph")[0].strip()


def _search_with(fetch, query: str, max_pages: int = 2) -> list[Extraction]:
    """Category listing (no text-search param observed): scan first pages and
    keep SKUs whose product model (from skuName) appears in the query."""
    q = query.lower()
    out = []
    for page in range(1, max_pages + 1):
        for e in _fetch_page(fetch, page):
            if _model_key(e.title) and _model_key(e.title) in q:
                out.append(e)
    return out


def fetch_search(query: str) -> list[Extraction]:
    return _search_with(post_json, query)


class OnePlusAdapter:
    """Implements ports.RetailerAdapter for OnePlus India (mallapi)."""

    store_name = StoreName.ONEPLUS_INDIA

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        return _search_with(self._http.post_json, query)

    def fetch_product(self, url: str) -> Extraction:
        import re

        m = re.search(r"[?&]sku=(\d+)", url)
        for page in (1, 2):
            for e in _fetch_page(self._http.post_json, page):
                if m and e.external_product_id == m.group(1):
                    return e
                if not m and e.product_url == url:
                    return e
        return Extraction(title="", price=None, source=SourceType.PUBLIC_API, product_url=url)
