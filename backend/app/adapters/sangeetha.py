"""Sangeetha Mobiles — own search JSON API (source=SourceType.PUBLIC_API).

Evidence (browser spike 2026-12-11): the site's search box calls
POST https://www.sangeetha.com/b/customer/api/search/products with
{keyword, type:"desktop", offset, limit, user_id:"", pinCode:"560068"}
(pinCode was the browser-geolocated default). Verified callable with plain
httpx. Items: item_fullname, sale_price, mrp (0 when unset → mop fallback),
product_id, item_code, stock_status. Product URL pattern
/product-details/<fullname-slug>-<code-slug>/<product_id> verified HTTP 200.
"""

import re

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, post_json

BASE = "https://www.sangeetha.com"
SEARCH_API_URL = "https://www.sangeetha.com/b/customer/api/search/products"
DEFAULT_PINCODE = "560068"  # observed browser-geolocated default (Bengaluru)
_HEADERS = {"Referer": "https://www.sangeetha.com/", "Content-Type": "application/json"}


def _int(v):
    try:
        n = int(round(float(v)))
        return n if n > 0 else None
    except (TypeError, ValueError):
        return None


def _slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


def parse_search_json(data: dict) -> list[Extraction]:
    items = ((data or {}).get("data") or {}).get("product_list") or []
    out = []
    for p in items:
        price = _int(p.get("sale_price"))
        mrp = _int(p.get("mrp")) or _int(p.get("mop"))
        if mrp is not None and price is not None and mrp < price:
            mrp = None
        code_slug = re.sub(r"[^a-z0-9]+", "", (p.get("item_code") or "").lower())
        slug = _slugify(p.get("item_fullname") or "")
        url = f"{BASE}/product-details/{slug}-{code_slug}/{p.get('product_id')}"
        stock = p.get("stock_status")
        out.append(
            Extraction(
                title=p.get("item_fullname") or "",
                price=price,
                mrp=mrp,
                in_stock=True if stock == 1 else (False if stock == 0 else None),
                seller=StoreName.SANGEETHA_MOBILES,
                colour=p.get("color"),
                source=SourceType.PUBLIC_API,
                product_url=url,
                external_product_id=p.get("item_code") or str(p.get("product_id") or ""),
            )
        )
    return out


def _search_with(fetch, keyword: str) -> list[Extraction]:
    data = fetch(
        SEARCH_API_URL,
        {
            "keyword": keyword,
            "type": "desktop",
            "offset": "0",
            "limit": "15",
            "user_id": "",
            "pinCode": DEFAULT_PINCODE,
        },
        headers=_HEADERS,
    )
    return parse_search_json(data)


def fetch_search(query: str) -> list[Extraction]:
    return _search_with(post_json, query)


class SangeethaAdapter:
    """Implements ports.RetailerAdapter for Sangeetha Mobiles (search API)."""

    store_name = StoreName.SANGEETHA_MOBILES

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        return _search_with(self._http.post_json, query)

    def fetch_product(self, url: str) -> Extraction:
        m = re.search(r"/(\d+)/?$", url)
        if m:
            keyword = " ".join(re.findall(r"[a-z0-9]+", url.lower())[:4])
            for e in _search_with(self._http.post_json, keyword):
                if (
                    e.product_url.rstrip("/").endswith("/" + m.group(1))
                    or e.external_product_id
                    and m.group(1) in e.external_product_id
                ):
                    return e
            for e in self.search(keyword):
                if e.product_url.endswith("/" + m.group(1)):
                    return e
        return Extraction(title="", price=None, source=SourceType.PUBLIC_API, product_url=url)
