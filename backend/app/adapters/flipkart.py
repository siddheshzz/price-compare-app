"""Flipkart — server-rendered HTML/JSON-LD parser (source=SourceType.HTML).

Evidence (M0 + M4 investigation, 2026-12-11): search and product pages return
200 to a plain httpx GET. Product pages carry a JSON-LD Product whose
offers.price matches the visible base price (₹91,499 for S25 256GB Navy,
corroborated by the variant card and the "Pay ₹91,499 • No Cost EMI" line).
The current storage's variant card on the same page shows the struck MRP
(₹1,14,999). "Up to ₹70,150" exchange/bank figures are conditional and are
never used as the base price (AGENT.md §7.8).
"""

import json
import re
from urllib.parse import parse_qs, quote, urlparse

from bs4 import BeautifulSoup

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, fetch_html, parse_inr

BASE = "https://www.flipkart.com"


def _clean(s) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def parse_search_cards(html: str) -> list[Extraction]:
    """Discovery-only candidates: title + product URL (+pid). Price is filled
    in from the product page, so search cards carry price=None honestly."""
    soup = BeautifulSoup(html, "lxml")
    seen, out = set(), []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/p/" not in href or "pid=" not in href:
            continue
        pid = parse_qs(urlparse(href).query).get("pid", [None])[0]
        if not pid or pid in seen:
            continue
        text = _clean(a.get_text(" "))
        text = re.sub(r"^Add to Compare\s*", "", text)
        # Any brand: the catalogue matcher decides relevance later. Skip only
        # link noise (image-only anchors, "View Details" style links).
        if len(text) < 12 or not re.search(r"[A-Za-z]{3,}", text):
            continue
        seen.add(pid)
        path = urlparse(href).path
        out.append(
            Extraction(
                title=text,
                price=None,
                mrp=None,
                in_stock=None,
                seller=None,
                source=SourceType.HTML,
                product_url=f"{BASE}{path}?pid={pid}",
                external_product_id=pid,
            )
        )
    return out


def _jsonld_product(soup):
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
        except (ValueError, TypeError):
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if isinstance(item, dict) and item.get("@type") == "Product":
                return item
    return None


def _variant_card_prices(soup, storage_gb, ram_gb):
    """(price, mrp) from the variant-selector card for this storage/RAM."""
    pattern = rf"{storage_gb}\s*GB\s*\+\s*{ram_gb}\s*GB" if ram_gb else rf"{storage_gb}\s*GB\s*\+"
    for a in soup.find_all("a", href=True):
        text = _clean(a.get_text(" "))
        if not re.search(pattern, text):
            continue
        struck, plain = None, None
        for el in a.find_all(string=re.compile(r"[\d,]{4,}")):
            amt = parse_inr(el)
            if not amt:
                continue
            style = ""
            node = el.parent
            while node is not None and node.name != "a":
                style += node.get("style", "") if hasattr(node, "get") else ""
                node = node.parent
            if "line-through" in style:
                struck = amt
            elif "₹" in el:
                plain = amt
        return plain, struck
    return None, None


def parse_product_html(html: str, url: str) -> Extraction:
    soup = BeautifulSoup(html, "lxml")
    product = _jsonld_product(soup) or {}
    offers = product.get("offers") or {}
    h1 = soup.find("h1")
    title = _clean(h1.get_text(" ")) if h1 else (product.get("name") or "")
    price = offers.get("price")
    price = int(price) if price is not None else None

    m = re.search(r"\((?:[^,]+,\s*)?(\d+)\s*GB\)", title)
    storage = int(m.group(1)) if m else None
    m = re.search(r"(\d+)\s*GB RAM", title)
    ram = int(m.group(1)) if m else None

    card_price, card_mrp = (None, None)
    if storage:
        card_price, card_mrp = _variant_card_prices(soup, storage, ram)
    # Variant card and JSON-LD must agree; if they disagree, trust neither
    # silently — price=None yields ReadingStatus.UNAVAILABLE, not a wrong price.
    if card_price is not None and price is not None and card_price != price:
        price = None
    elif card_price is not None:
        price = card_price

    seller = None
    for el in soup.find_all(string=re.compile(r"Seller\s*:")):
        m = re.search(r"Seller\s*:\s*([^\n]{1,80})", _clean(el.parent.get_text(" ")))
        if m:
            seller = re.split(r"\s{2,}|See other", m.group(1))[0].strip() or None
        break
    if not seller:
        seller = (
            (offers.get("seller") or {}).get("name")
            if isinstance(offers.get("seller"), dict)
            else None
        ) or StoreName.FLIPKART

    availability = str(offers.get("availability", ""))
    return Extraction(
        title=title,
        price=price,
        mrp=card_mrp,
        in_stock=True if availability.endswith("InStock") else (False if availability else None),
        seller=seller,
        colour=product.get("color"),
        source=SourceType.HTML,
        product_url=url,
        external_product_id=product.get("sku"),
    )


def search_url(query: str) -> str:
    return f"{BASE}/search?q={quote(query)}"


def fetch_search(query: str) -> list[Extraction]:
    return parse_search_cards(fetch_html(search_url(query)))


def fetch_product(url: str) -> Extraction:
    return parse_product_html(fetch_html(url), url)


class FlipkartAdapter:
    """Implements ports.RetailerAdapter for Flipkart (source=SourceType.HTML)."""

    store_name = StoreName.FLIPKART

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        return parse_search_cards(self._http.fetch_html(search_url(query)))

    def fetch_product(self, url: str) -> Extraction:
        return parse_product_html(self._http.fetch_html(url), url)
