"""Poorvika — Next.js server-rendered search (source=SourceType.HTML).

Evidence (browser spike + httpx verification 2026-12-11): the site search
navigates to /<query>/s?slug=<query>&q=<query>; that page is SSR'd and its
__NEXT_DATA__ contains results[].hits[].document product records (name,
selling_price, mrp[{price:[{price}]}], slug, stock_status). Verified
fetchable with plain httpx. Product URL pattern /<slug>/p (observed links).
"""

import json
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, fetch_html, parse_inr

BASE = "https://poorvika.com"


def _product_docs(node):
    """Yield product-like dicts anywhere in the Next data tree (deduped by slug)."""
    seen, out = set(), []

    def walk(o):
        if isinstance(o, dict):
            if "selling_price" in o and "slug" in o and "name" in o and o.get("slug") not in seen:
                seen.add(o["slug"])
                out.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(node)
    return out


def _mrp_from(doc) -> int | None:
    mrp = doc.get("mrp")
    try:
        if isinstance(mrp, list) and mrp:
            return parse_inr(mrp[0]["price"][0]["price"])
        return parse_inr(mrp)
    except (KeyError, IndexError, TypeError):
        return None


def _docs_to_extractions(docs) -> list[Extraction]:
    out = []
    for doc in docs:
        slug = doc.get("slug") or ""
        out.append(
            Extraction(
                title=doc.get("name") or "",
                price=parse_inr(doc.get("selling_price") or doc.get("price")),
                mrp=_mrp_from(doc),
                in_stock=True
                if str(doc.get("stock_status") or doc.get("availability") or "")
                .lower()
                .startswith("in")
                else None,
                seller=StoreName.POORVIKA,
                source=SourceType.HTML,
                product_url=f"{BASE}/{slug}/p" if slug else BASE,
                external_product_id=doc.get("item_code") or doc.get("code"),
            )
        )
    return out


def parse_next_data(html: str) -> list[Extraction]:
    soup = BeautifulSoup(html, "lxml")
    script = soup.find("script", id="__NEXT_DATA__")
    if not script or not script.string:
        return []
    try:
        data = json.loads(script.string)
    except ValueError:
        return []
    return _docs_to_extractions(_product_docs(data))


def search_url(query: str) -> str:
    q = quote_plus(query)
    return f"{BASE}/{q}/s?slug={q}&q={q}"


def fetch_search(query: str) -> list[Extraction]:
    return parse_next_data(fetch_html(search_url(query)))


def fetch_product(url: str) -> Extraction:
    slug = url.split("poorvika.com/")[-1].split("/")[0]
    results = parse_next_data(fetch_html(url))
    found = next((e for e in results if e.product_url.endswith(f"/{slug}/p")), None)
    return found or Extraction(title="", price=None, source=SourceType.HTML, product_url=url)


class PoorvikaAdapter:
    """Implements ports.RetailerAdapter for Poorvika (SSR Next data)."""

    store_name = StoreName.POORVIKA

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        return parse_next_data(self._http.fetch_html(search_url(query)))

    def fetch_product(self, url: str) -> Extraction:
        slug = url.split("poorvika.com/")[-1].split("/")[0]
        results = parse_next_data(self._http.fetch_html(url))
        found = next((e for e in results if e.product_url.endswith(f"/{slug}/p")), None)
        return found or Extraction(title="", price=None, source=SourceType.HTML, product_url=url)
