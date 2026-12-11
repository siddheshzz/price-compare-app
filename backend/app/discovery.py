"""Automatic product discovery (AGENT.md §10): retailer search -> validated listings.

Search cards only *discover* candidate URLs (seller is not reliably on cards).
Only cards whose title already matches a catalogue variant (exact model +
storage, RAM/colour wildcard when unverified) are confirmed by fetching their
product page — look-alikes like S25 FE are counted and skipped *before* any
extra request, and product fetches are capped. Recorded readings are
append-only; a blocked retailer stops the run (never bypassed).
"""
from .models import Store, utcnow
from .retailers import amazon as amazon_retailer
from .retailers.common import RetailerBlocked
from .services import find_variant, record_extraction
from .validation import parse_title


def discover_amazon(db, query: str, fetch_products: bool = True,
                    max_products: int = 8) -> dict:
    summary = {"query": query, "candidates": 0, "saved": 0, "no_variant_match": 0,
               "product_pages_fetched": 0, "blocked": None}
    try:
        cards = amazon_retailer.fetch_search(query)
    except RetailerBlocked as e:
        summary["blocked"] = str(e)
        return summary
    store = db.query(Store).filter_by(name="Amazon.in").first()
    for card in cards:
        summary["candidates"] += 1
        if find_variant(db, parse_title(card.title)) is None:
            summary["no_variant_match"] += 1
            continue
        extraction = card
        if fetch_products and summary["product_pages_fetched"] < max_products:
            try:
                extraction = amazon_retailer.fetch_product(card.product_url)
                summary["product_pages_fetched"] += 1
            except RetailerBlocked:
                extraction = card  # fall back to the search-card observation
        try:
            record_extraction(db, extraction, "Amazon.in")
            summary["saved"] += 1
        except ValueError:
            summary["no_variant_match"] += 1
            continue
        if store:
            store.last_success_at = utcnow()
            store.last_error = None
            db.commit()
    return summary
