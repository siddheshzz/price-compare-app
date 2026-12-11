"""Bajaj Electronics — server-rendered search cards (source=SourceType.HTML).

Evidence (2026-12-11): /product/search?q=<brand> is server-rendered with
product-title anchors (/<slug>) and prices in the enclosing card element
(selling price first, struck MRP second). Exact-phrase multi-word queries
return no results on their search, so search retries with the brand token
(observed: q=Samsung works, q="Samsung Galaxy S25" is empty). Bajaj does
not stock Galaxy S25 (base) but lists iPhone 18 Pro Max variants.
"""

import re
from urllib.parse import quote_plus, urlparse

from bs4 import BeautifulSoup

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, fetch_html, parse_inr

BASE = "https://www.bajajelectronics.com"


def _clean(s) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip()


def _amounts(text: str) -> list[int]:
    return [a for a in (parse_inr(m) for m in re.findall(r"₹\s*[\d,]+", text)) if a]


def _card_prices(text: str):
    amounts = _amounts(text)
    if not amounts:
        return None, None
    if len(amounts) >= 2 and amounts[1] > amounts[0]:
        return amounts[0], amounts[1]  # selling first, MRP second (observed)
    return amounts[0], None


def _ancestor_with_price(node, levels: int = 10) -> str:
    current = node
    for _ in range(levels):
        if current is None:
            break
        text = _clean(current.get_text(" "))
        if "₹" in text:
            return text
        current = current.parent
    return ""


def parse_search_cards(html: str) -> list[Extraction]:
    soup = BeautifulSoup(html, "lxml")
    seen, out = set(), []
    for a in soup.find_all("a", href=True):
        text = _clean(a.get_text(" "))
        href = a["href"]
        if (
            not text
            or ("GB" not in text and "TB" not in text)
            or not re.search(r"Galaxy|iPhone|OnePlus", text, re.I)
        ):
            continue
        path = urlparse(href).path
        if path in seen or not path.startswith("/"):
            continue
        seen.add(path)
        price, mrp = _card_prices(_ancestor_with_price(a))
        out.append(
            Extraction(
                title=text,
                price=price,
                mrp=mrp,
                in_stock=True if price else None,
                seller=StoreName.BAJAJ_ELECTRONICS,
                source=SourceType.HTML,
                product_url=BASE + path,
                external_product_id=path.strip("/"),
            )
        )
    return out


def parse_product_html(html: str, url: str) -> Extraction:
    soup = BeautifulSoup(html, "lxml")
    h1 = soup.find("h1")
    raw_title = _clean(soup.title.get_text(" ")) if soup.title else ""
    title = _clean(h1.get_text(" ")) if h1 else raw_title.split(" - ", 1)[-1].strip()
    price, mrp = (None, None)
    if h1:
        price, mrp = _card_prices(_ancestor_with_price(h1, levels=14))
    text = _clean(soup.get_text(" "))
    if price is None:
        # No <h1> on Bajaj PDPs: price follows the title text in the body.
        idx = text.find(title) if title else -1
        window = text[idx : idx + 600] if idx >= 0 else text[:600]
        amounts = _amounts(window)
        if amounts:
            price = amounts[0]
            mrp = amounts[1] if len(amounts) > 1 and amounts[1] > price else None
    in_stock = None
    if price:
        head = text.lower()
        in_stock = "out of stock" not in head.split("similar products")[0]
    return Extraction(
        title=title,
        price=price,
        mrp=mrp,
        in_stock=in_stock,
        seller=StoreName.BAJAJ_ELECTRONICS,
        source=SourceType.HTML,
        product_url=url,
    )


def search_url(query: str) -> str:
    return f"{BASE}/product/search?q={quote_plus(query)}"


def _search_with(fetch, query: str) -> list[Extraction]:
    cards = parse_search_cards(fetch(search_url(query)))
    if not cards:
        first = query.strip().split()[0] if query.strip() else ""
        if first and first != query:
            cards = parse_search_cards(fetch(search_url(first)))
    return cards


def fetch_search(query: str) -> list[Extraction]:
    return _search_with(fetch_html, query)


class BajajAdapter:
    """Implements ports.RetailerAdapter for Bajaj Electronics."""

    store_name = StoreName.BAJAJ_ELECTRONICS

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        return _search_with(self._http.fetch_html, query)

    def fetch_product(self, url: str) -> Extraction:
        return parse_product_html(self._http.fetch_html(url), url)
