"""Application service: recording extractions and building comparisons.

Depends on domain (matching/validation) + infrastructure repositories.
Knows nothing about HTTP frameworks or concrete retailers.
"""

from datetime import UTC, datetime, timedelta

from ..domain.consensus import as_utc
from ..domain.constants import ReadingStatus
from ..domain.extraction import Extraction
from ..domain.matching import parse_title
from ..domain.validation import validate
from ..infrastructure.repositories import (
    ListingRepository,
    ReadingRepository,
    StoreRepository,
    VariantRepository,
)


class PriceService:
    def __init__(self, db):
        self.db = db
        self.variants = VariantRepository(db)
        self.stores = StoreRepository(db)
        self.listings = ListingRepository(db)
        self.readings = ReadingRepository(db)

    def find_variant(self, parsed):
        return self.variants.find_matching(parsed)

    def record_extraction(self, extraction: Extraction, store_name: str):
        store = self.stores.by_name(store_name)
        if not store:
            raise ValueError(f"unknown store: {store_name}")
        variant = self.variants.find_matching(parse_title(extraction.title))
        if variant is None:
            raise ValueError(f"no catalogue variant matches title: {extraction.title!r}")

        listing = self.listings.get_or_create(
            variant_id=variant.id,
            store_id=store.id,
            product_url=extraction.product_url,
            external_product_id=extraction.external_product_id,
        )
        result = validate(
            extraction,
            variant_brand=variant.product.brand,
            variant_model=variant.product.model,
            variant_storage_gb=variant.storage_gb,
            variant_ram_gb=variant.ram_gb,
            variant_colour=variant.colour,
            reference_price=variant.reference_price,
            previous_price=self.readings.previous_accepted_price(listing.id),
        )
        return self.readings.add(
            listing_id=listing.id,
            extraction=extraction,
            status=result.status,
            reason="; ".join(result.reasons) or None,
        )

    def get_compare(self, variant_id: int, now=None) -> list[dict]:
        """One row per store: lowest valid (accepted) reading wins.

        Stale after 12h (flagged); readings older than 48h are hidden.
        Flagged readings are never sorted ahead of accepted ones.
        """
        now = now or datetime.now(UTC)
        rows = []
        for listing, latest in self.readings.latest_per_listing(
            self.listings.for_variant(variant_id)
        ):
            observed = as_utc(latest.observed_at)
            if observed < now - timedelta(hours=48):
                continue
            store = self.stores.by_id(listing.store_id)
            rows.append(
                {
                    "store": store.name if store else None,
                    "price": latest.price,
                    "mrp": latest.mrp,
                    "in_stock": latest.in_stock,
                    "seller": latest.seller,
                    "source": latest.source,
                    "status": latest.status,
                    "reason": latest.reason,
                    "product_url": listing.product_url,
                    "observed_at": observed,
                    "stale": observed < now - timedelta(hours=12),
                }
            )
        rows.sort(
            key=lambda r: (
                r["status"] != ReadingStatus.ACCEPTED,
                r["price"] is None,
                r["price"] or 0,
            )
        )
        by_store: dict = {}
        for r in rows:  # marketplace listings of one store must not repeat it
            cur = by_store.get(r["store"])
            if cur is None or (
                cur["status"] != ReadingStatus.ACCEPTED and r["status"] == ReadingStatus.ACCEPTED
            ):
                by_store[r["store"]] = r
        return sorted(
            by_store.values(),
            key=lambda r: (
                r["status"] != ReadingStatus.ACCEPTED,
                r["price"] is None,
                r["price"] or 0,
            ),
        )


# --- module-level convenience wrappers (back-compat for older callers) ---


def find_variant(db, parsed, extraction=None):
    return PriceService(db).find_variant(parsed)


def record_extraction(db, extraction: Extraction, store_name: str):
    return PriceService(db).record_extraction(extraction, store_name)
