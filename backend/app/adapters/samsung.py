"""Samsung India — browser-rendered AI search + product pages (source=SourceType.BROWSER).

Evidence (browser spike 2026-12-11): samsung.com/in/aisearch renders results
only after JS (its XHR search API 403s to plain httpx). Rendered cards
(.aisearch-product) carry name/colour/storage-chips/price/MRP in text, and
product pages label "or ₹<price> MRP: ₹<mrp>". Samsung's own data sometimes
shows price > MRP (e.g. S25 128GB ₹81,499 vs MRP ₹74,999) — preserved and
flagged by domain validation, never corrected silently. "Certified
Re-Newed" listings are rejected by condition validation.
"""

import re
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .browser import BrowserFetcher
from .http import parse_inr

BASE = "https://www.samsung.com"
_AMOUNT = r"₹\s*([\d,]+(?:\.\d+)?)"


def _clean(s) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip()


def _amounts(text: str) -> list[int]:
    return [a for a in (parse_inr(m) for m in re.findall(_AMOUNT, text)) if a]


def _mrp(text: str) -> int | None:
    m = re.search(r"MRP:\s*" + _AMOUNT, text)
    return parse_inr(m.group(1)) if m else None


def _slug_variant(url_or_slug: str):
    """'…/galaxy-s25-navy-128gb-sm-s931bdbbins/' -> ('Navy', '128GB')."""
    slug = url_or_slug.rstrip("/").split("/")[-1]
    m = re.search(r"-(\d+)(gb|tb)-", slug)
    if not m:
        return None, None
    storage = f"{m.group(1)}{m.group(2).upper()}"
    colour_tokens = slug[: m.start()].split("-")
    # drop model tokens (galaxy, s25, ultra, fe, edge, plus…)
    colour_tokens = [
        t
        for t in colour_tokens
        if t not in {"galaxy", "ultra", "fe", "edge", "plus", "z", "fold", "flip"}
        and not re.search(r"\d", t)  # model codes: s25, a56, m36…
    ]
    colour = " ".join(t.capitalize() for t in colour_tokens if t) or None
    return colour, storage


def _title_from(name: str, url: str) -> str:
    colour, storage = _slug_variant(url)
    parts = [p for p in (colour, storage) if p]
    return f"{name} ({', '.join(parts)})" if parts else name


def parse_search_cards(html: str) -> list[Extraction]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for card in soup.select(".aisearch-product"):
        link = card.select_one("a[href]")
        if not link:
            continue
        href = link.get("href") or ""
        url = href if href.startswith("http") else BASE + href
        name = _clean(link.get("aria-label") or link.get_text(" "))
        text = _clean(card.get_text(" "))
        # Price sits before "Save Price:" / "Original Price :"; MRP is labelled.
        price_m = re.search(_AMOUNT + r"\s*(?:Save Price|Original Price)", text)
        if price_m:
            price = parse_inr(price_m.group(1))
        else:
            amounts = _amounts(text.split("MRP:")[0])
            price = amounts[0] if amounts else None
        out.append(
            Extraction(
                title=_title_from(name, url),
                price=price,
                mrp=_mrp(text),
                in_stock=True if price else None,
                seller=StoreName.SAMSUNG_INDIA,
                source=SourceType.BROWSER,
                product_url=url,
                external_product_id=link.get("data-modelcode"),
            )
        )
    return out


def parse_product_html(html: str, url: str) -> Extraction:
    soup = BeautifulSoup(html, "lxml")
    text = _clean(soup.get_text(" "))
    model = _clean(soup.title.get_text(" ")) if soup.title else ""
    model = model.split("|")[0].strip()
    mrp = _mrp(text)
    price_m = re.search(r"or\s+" + _AMOUNT + r"\s*MRP:", text)
    price = parse_inr(price_m.group(1)) if price_m else None
    if price is None:
        amounts = [a for a in _amounts(text) if a != mrp]
        price = amounts[0] if amounts else None
    return Extraction(
        title=_title_from(model, url),
        price=price,
        mrp=mrp,
        in_stock=True if price else None,
        seller=StoreName.SAMSUNG_INDIA,
        source=SourceType.BROWSER,
        product_url=url,
    )


def search_url(query: str) -> str:
    return f"{BASE}/in/aisearch/?searchvalue={quote_plus(query)}"


class SamsungAdapter:
    """Implements ports.RetailerAdapter for Samsung India (browser-rendered)."""

    store_name = StoreName.SAMSUNG_INDIA

    def __init__(self, browser: BrowserFetcher):
        self._browser = browser

    def search(self, query: str) -> list[Extraction]:
        return parse_search_cards(self._browser.fetch_html(search_url(query)))

    def fetch_product(self, url: str) -> Extraction:
        return parse_product_html(self._browser.fetch_html(url), url)
