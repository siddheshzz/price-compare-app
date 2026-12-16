"""Application service: automatic product discovery (AGENT.md §10).

Retailer-agnostic: works against any ports.RetailerAdapter from the
registry. Search -> catalogue pre-filter (look-alikes skipped before any
extra request) -> capped product-page confirmation -> append-only readings.
A blocked retailer stops that run; nothing is bypassed.

Every new listing is scored (domain.listing_match): confident matches go live
at once, doubtful ones wait in the admin review queue, wrong products are
rejected and remembered so later runs never fetch them again.
"""

from ..domain.constants import ListingMatch
from ..infrastructure.repositories import StoreRepository
from ..ports.retailers import RetailerAdapter, RetailerBlocked
from .price_service import ListingRejected, PriceService


class DiscoveryService:
    def __init__(self, db, adapters: dict[str, RetailerAdapter]):
        self.db = db
        self.adapters = adapters
        self.prices = PriceService(db)
        self.stores = StoreRepository(db)

    def discover(
        self, store_name: str, query: str, fetch_products: bool = True, max_products: int = 8
    ) -> dict:
        summary = {
            "query": query,
            "store": store_name,
            "candidates": 0,
            "saved": 0,
            "no_variant_match": 0,
            "product_pages_fetched": 0,
            "blocked": None,
            "live": 0,  # new or updated listings that are shown to users
            "pending_review": 0,
            "wrong_product": 0,
            "skipped_rejected": 0,
        }
        adapter = self.adapters.get(store_name)
        if adapter is None:
            raise ValueError(f"no adapter registered for store: {store_name}")
        try:
            cards = adapter.search(query)
        except RetailerBlocked as e:
            summary["blocked"] = str(e)
            return summary
        store = self.stores.by_name(store_name)
        fetch_all = getattr(adapter, "fetch_all", None)
        fetched_urls: set = set()
        recorded: set = set()
        new_listing_ids: set = set()
        for card in cards:
            summary["candidates"] += 1
            card_key = self.prices.variant_key(card.title)
            if card_key is None or not self.prices.is_known_or_new_variant(card.title):
                summary["no_variant_match"] += 1
                continue
            card_variant = self.prices.variant_for_title(card.title)
            if (
                store
                and card_variant is not None
                and self._was_rejected(card_variant.id, store.id, card.product_url)
            ):
                summary["skipped_rejected"] += 1
                continue
            extractions, confirmed = [card], False
            if fetch_products and summary["product_pages_fetched"] < max_products:
                try:
                    if fetch_all is not None:
                        # Multi-variant pages (Apple): fetch the page once,
                        # record every variant it carries (deduped below).
                        if card.product_url not in fetched_urls:
                            fetched_urls.add(card.product_url)
                            page = fetch_all(card.product_url)
                            extractions, confirmed = (page, True) if page else ([card], False)
                            summary["product_pages_fetched"] += 1
                    else:
                        fetched = adapter.fetch_product(card.product_url)
                        summary["product_pages_fetched"] += 1
                        # Prefer the fetched page only when it shows the SAME
                        # phone/size as the card; otherwise (empty or
                        # multi-variant pages) keep the card observation.
                        if self.prices.variant_key(fetched.title) == card_key and (
                            fetched.price is not None or card.price is None
                        ):
                            extractions, confirmed = [fetched], True
                except RetailerBlocked:
                    extractions = [card]  # fall back to the search-card observation
            for extraction in extractions:
                key = self.prices.variant_key(extraction.title)
                if key is None:
                    summary["no_variant_match"] += 1
                    continue
                eff_colour = extraction.colour or self.prices.parse(extraction.title).colour
                dedupe = (key, extraction.product_url, extraction.price, eff_colour)
                if dedupe in recorded:
                    continue
                recorded.add(dedupe)
                try:
                    reading = self.prices.record_extraction(
                        extraction, store_name, page_confirmed=confirmed, allow_new_variant=True
                    )
                except ListingRejected:
                    summary["skipped_rejected"] += 1
                    continue
                except ValueError:
                    summary["no_variant_match"] += 1
                    continue
                summary["saved"] += 1
                if reading.listing_id not in new_listing_ids:
                    new_listing_ids.add(reading.listing_id)
                    match = getattr(reading, "listing_match", None)
                    if match == ListingMatch.PENDING_REVIEW:
                        summary["pending_review"] += 1
                    elif match == ListingMatch.REJECTED:
                        summary["wrong_product"] += 1
                    elif match in (ListingMatch.AUTO_APPROVED, ListingMatch.APPROVED, None):
                        summary["live"] += 1
                if store:
                    self.stores.mark_success(store)
        return summary

    def _was_rejected(self, variant_id, store_id, url) -> bool:
        listing = self.prices.listings.find(
            variant_id=variant_id, store_id=store_id, product_url=url
        )
        return bool(listing and listing.match_status == ListingMatch.REJECTED)
