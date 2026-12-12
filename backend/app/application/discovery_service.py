"""Application service: automatic product discovery (AGENT.md §10).

Retailer-agnostic: works against any ports.RetailerAdapter from the
registry. Search -> catalogue pre-filter (look-alikes skipped before any
extra request) -> capped product-page confirmation -> append-only readings.
A blocked retailer stops that run; nothing is bypassed.
"""

from ..domain.matching import parse_title
from ..infrastructure.repositories import StoreRepository
from ..ports.retailers import RetailerAdapter, RetailerBlocked
from .price_service import PriceService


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
        for card in cards:
            summary["candidates"] += 1
            if self.prices.find_variant(parse_title(card.title)) is None:
                summary["no_variant_match"] += 1
                continue
            extractions = [card]
            if fetch_products and summary["product_pages_fetched"] < max_products:
                try:
                    if fetch_all is not None:
                        # Multi-variant pages (Apple): fetch the page once,
                        # record every variant it carries (deduped below).
                        if card.product_url not in fetched_urls:
                            fetched_urls.add(card.product_url)
                            extractions = fetch_all(card.product_url) or [card]
                            summary["product_pages_fetched"] += 1
                    else:
                        fetched = adapter.fetch_product(card.product_url)
                        summary["product_pages_fetched"] += 1
                        # Prefer the fetched page only when it is the SAME
                        # variant as the card; otherwise (empty/multi-variant
                        # pages) keep the card observation.
                        card_variant = self.prices.find_variant(parse_title(card.title))
                        fetched_variant = self.prices.find_variant(parse_title(fetched.title))
                        if (
                            fetched_variant is not None
                            and fetched_variant.id == (card_variant.id if card_variant else None)
                            and (fetched.price is not None or card.price is None)
                        ):
                            extractions = [fetched]
                except RetailerBlocked:
                    extractions = [card]  # fall back to the search-card observation
            for extraction in extractions:
                variant = self.prices.find_variant(parse_title(extraction.title))
                if variant is None:
                    summary["no_variant_match"] += 1
                    continue
                eff_colour = extraction.colour or parse_title(extraction.title).colour
                key = (variant.id, extraction.product_url, extraction.price, eff_colour)
                if key in recorded:
                    continue
                recorded.add(key)
                try:
                    self.prices.record_extraction(extraction, store_name)
                    summary["saved"] += 1
                except ValueError:
                    summary["no_variant_match"] += 1
                    continue
                if store:
                    self.stores.mark_success(store)
        return summary
