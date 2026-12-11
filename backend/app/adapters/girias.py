"""Girias (giriasindia.com) — server-rendered HTML parser (source=SourceType.HTML).

Evidence (2026-12-11 probes, docs/VENDOR-RESEARCH.md): homepage links to
/search?q=…; search cards and product pages are server-rendered. Product
pages label prices explicitly ("MRP Price:", "Girias Price:") — those labels
are authoritative here even when the values disagree with search cards or
with each other; domain validation flags price>MRP rather than hiding it.
Cash-back amounts are conditional offers and are always excluded (§7.8).
"""

import re
from urllib.parse import quote_plus, urlparse

from bs4 import BeautifulSoup

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, fetch_html, parse_inr

BASE = "https://www.giriasindia.com"
_CASHBACK_RE = re.compile(r"cash-?back", re.I)
_MRP_LABEL_RE = re.compile(r"MRP Price:\s*₹\s*([\d,]+)", re.I)
_PRICE_LABEL_RE = re.compile(r"Girias Price:\s*₹\s*([\d,]+)", re.I)


def _clean(s) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def _amounts(text: str) -> list[int]:
    return [a for a in (parse_inr(m) for m in re.findall(r"₹\s*[\d,]+", text)) if a]


def _card_prices(text: str):
    """(price, mrp) from a search card, ignoring any cash-back amount."""
    usable = _CASHBACK_RE.split(text)[0]
    amounts = _amounts(usable)
    if not amounts:
        return None, None
    if "% off" in usable and len(amounts) >= 2:
        return amounts[1], amounts[0]
    mrp = amounts[1] if len(amounts) > 1 and amounts[1] > amounts[0] else None
    return amounts[0], mrp


def parse_search_cards(html: str) -> list[Extraction]:
    soup = BeautifulSoup(html, "lxml")
    seen, out = set(), []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/product/" not in href:
            continue
        text = _clean(a.get_text(" "))
        # Card titles look like "GALAXY S25 (12/256) (S931BC) - MOBILE PHONE - …"
        title = text.split(" - MOBILE PHONE")[0].strip()
        if (
            not title
            or "GALAXY" not in title.upper()
            and "IPHONE" not in title.upper()
            and "ONEPLUS" not in title.upper()
        ):
            continue
        url = BASE + urlparse(href).path
        if url in seen:
            continue
        seen.add(url)
        price, mrp = _card_prices(text)
        sku = re.search(r"\(([A-Z0-9]{5,})\)\s*$", title)
        out.append(
            Extraction(
                title=title,
                price=price,
                mrp=mrp,
                in_stock=True if price else None,
                seller=None,
                source=SourceType.HTML,
                product_url=url,
                external_product_id=sku.group(1) if sku else None,
            )
        )
    return out


def parse_product_html(html: str, url: str) -> Extraction:
    soup = BeautifulSoup(html, "lxml")
    h1 = soup.find("h1")
    title_tag = soup.title.get_text(" ", strip=True) if soup.title else ""
    title = _clean(h1.get_text(" ")) if h1 else title_tag.split(" - MOBILE PHONE")[0]
    text = _clean(soup.get_text(" "))
    mrp_m = _MRP_LABEL_RE.search(text)
    price_m = _PRICE_LABEL_RE.search(text)
    sku = re.search(r"\(([A-Z0-9]{5,})\)", title)
    return Extraction(
        title=title,
        price=parse_inr(price_m.group(1)) if price_m else None,
        mrp=parse_inr(mrp_m.group(1)) if mrp_m else None,
        in_stock=True if price_m else None,
        seller=StoreName.GIRIAS,
        source=SourceType.HTML,
        product_url=url,
        external_product_id=sku.group(1) if sku else None,
    )


def search_url(query: str) -> str:
    # Girias search expects '+'-joined words; a trailing storage token
    # ("... 256GB") makes it return zero products (observed live), so the
    # adapter retries with the simplified model query in _search_with.
    return f"{BASE}/search?q={quote_plus(query)}"


def _simplified(query: str) -> str:
    return _clean(re.sub(r"\b\d+\s*(GB|TB)\b", "", query, flags=re.I))


def _search_with(fetch, query: str) -> list[Extraction]:
    cards = parse_search_cards(fetch(search_url(query)))
    if not cards:
        simple = _simplified(query)
        if simple and simple != query:
            cards = parse_search_cards(fetch(search_url(simple)))
    return cards


def fetch_search(query: str) -> list[Extraction]:
    return _search_with(fetch_html, query)


def fetch_product(url: str) -> Extraction:
    return parse_product_html(fetch_html(url), url)


class GiriasAdapter:
    """Implements ports.RetailerAdapter for Girias."""

    store_name = StoreName.GIRIAS

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        return _search_with(self._http.fetch_html, query)

    def fetch_product(self, url: str) -> Extraction:
        return parse_product_html(self._http.fetch_html(url), url)
