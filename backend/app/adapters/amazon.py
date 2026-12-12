"""Amazon.in — server-rendered HTML parser (source=SourceType.HTML).

Evidence (M0, 2026-12-11): search pages and /dp/ product pages return 200 to a
plain httpx GET; prices live in `.a-price .a-offscreen`. No public price API
was observed, so none is claimed. Amazon's own seller is per-listing on the
product page, not reliably present on search cards (seller=None there, which
validation flags — honest, not invented).
"""

import re
from urllib.parse import quote

from bs4 import BeautifulSoup

from ..domain.constants import SourceType, StoreName
from ..domain.extraction import Extraction
from .http import HttpFetcher, fetch_html, parse_inr

BASE = "https://www.amazon.in"


def _clean(s) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def parse_search_cards(html: str) -> list[Extraction]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for card in soup.select("[data-component-type='s-search-result'][data-asin]"):
        asin = card.get("data-asin")
        title_el = card.select_one("[data-cy='title-recipe']") or card.select_one("h2")
        if not title_el or not asin:
            continue
        title = _clean(title_el.get_text(" "))
        link = (
            card.select_one(f"a[href*='/dp/{asin}']")
            or card.select_one("h2 a")
            or card.select_one("a[href*='/dp/']")
        )
        href = link["href"] if link and link.has_attr("href") else f"/dp/{asin}"
        url = (
            href.split("?")[0]
            if href.startswith("/dp/")
            else (BASE + href.split("?")[0] if href.startswith("/") else href)
        )
        if url.startswith("/"):
            url = BASE + url
        prices = [parse_inr(e.get_text()) for e in card.select(".a-price .a-offscreen")]
        prices = [p for p in prices if p]
        price = prices[0] if prices else None
        mrp = next((p for p in prices[1:] if price and p > price), None)
        strikethrough = card.select_one(".a-text-price .a-offscreen")
        if strikethrough:
            mrp = parse_inr(strikethrough.get_text()) or mrp
        out.append(
            Extraction(
                title=title,
                price=price,
                mrp=mrp,
                in_stock=True if price else None,
                seller=None,
                source=SourceType.HTML,
                product_url=url,
                external_product_id=asin,
            )
        )
    return out


def parse_product_html(html: str, url: str) -> Extraction:
    soup = BeautifulSoup(html, "lxml")

    def text(sel):
        el = soup.select_one(sel)
        return _clean(el.get_text(" ")) if el else None

    price = parse_inr(text("#corePrice_feature_div .a-offscreen") or text(".a-price .a-offscreen"))
    mrp_el = soup.select_one(
        "#corePrice_feature_div .a-text-price .a-offscreen"
    ) or soup.select_one(".a-text-price .a-offscreen")
    mrp = parse_inr(mrp_el.get_text()) if mrp_el else None
    availability = text("#availability") or ""
    seller = text("#sellerProfileTriggerId") or text("#merchant-info")
    if seller:
        seller = re.sub(r"^sold by\s*", "", seller, flags=re.I).strip() or None
    asin_m = re.search(r"/dp/([A-Z0-9]{10})", url)
    return Extraction(
        title=text("#productTitle") or "",
        price=price,
        mrp=mrp,
        in_stock=("in stock" in availability.lower()) if availability else None,
        seller=seller,
        source=SourceType.HTML,
        product_url=url,
        external_product_id=asin_m.group(1) if asin_m else None,
    )


def search_url(query: str) -> str:
    return f"{BASE}/s?k={quote(query)}"


def _fetch_checked(url: str) -> str:
    """Amazon throttles automated bursts with a tiny interstitial page
    (observed: ~2.3 KB, no captcha text). Treat that as blocked, honestly."""
    from ..ports.retailers import RetailerBlocked

    html = fetch_html(url)
    if len(html) < 20000:
        raise RetailerBlocked(f"suspicious tiny response ({len(html)} bytes) for {url}")
    return html


def fetch_search(query: str) -> list[Extraction]:
    return parse_search_cards(_fetch_checked(search_url(query)))


def fetch_product(url: str) -> Extraction:
    return parse_product_html(_fetch_checked(url), url)


class AmazonAdapter:
    """Implements ports.RetailerAdapter for Amazon.in (source=SourceType.HTML)."""

    store_name = StoreName.AMAZON_IN

    def __init__(self, http: HttpFetcher):
        self._http = http

    def search(self, query: str) -> list[Extraction]:
        return parse_search_cards(self._fetch_checked(search_url(query)))

    def fetch_product(self, url: str) -> Extraction:
        return parse_product_html(self._fetch_checked(url), url)

    def _fetch_checked(self, url: str) -> str:
        from ..ports.retailers import RetailerBlocked

        html = self._http.fetch_html(url)
        if len(html) < 20000:
            raise RetailerBlocked(f"suspicious tiny response ({len(html)} bytes) for {url}")
        return html
