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
        parsed = parse_title(extraction.title)
        colour = extraction.colour or parsed.colour
        variant = self.variants.find_matching(parsed)
        if variant is None:
            raise ValueError(f"no catalogue variant matches title: {extraction.title!r}")

        listing = self.listings.get_or_create(
            variant_id=variant.id,
            store_id=store.id,
            product_url=extraction.product_url,
            external_product_id=extraction.external_product_id,
            colour=colour,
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
            colour=colour,
        )

    def get_compare(self, variant_id: int, colour: str | None = None, now=None) -> list[dict]:
        """One row per store: lowest valid (accepted) reading wins.

        Stale after 12h (flagged); readings older than 48h are hidden.
        Flagged readings are never sorted ahead of accepted ones.
        When colour is given, only readings of that colour are considered
        (legacy readings without a recorded colour are excluded).
        """
        now = now or datetime.now(UTC)
        rows = []
        for listing, latest in self.readings.latest_per_listing(
            self.listings.for_variant(variant_id), colour=colour
        ):
            observed = as_utc(latest.observed_at)
            if observed < now - timedelta(hours=48):
                continue
            effective_colour = latest.colour or listing.colour
            if colour and (not effective_colour or effective_colour.lower() != colour.lower()):
                continue
            store = self.stores.by_id(listing.store_id)
            rows.append(
                {
                    "store": store.name if store else None,
                    "price": latest.price,
                    "mrp": latest.mrp,
                    "in_stock": latest.in_stock,
                    "seller": latest.seller,
                    "colour": effective_colour,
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

    def get_colours(self, variant_id: int, now=None) -> list[str]:
        """Distinct colours observed for this variant (recent readings first by count)."""
        now = now or datetime.now(UTC)
        listings = self.listings.for_variant(variant_id)
        counts: dict[str, int] = {}
        for reading in self.readings.list_for_listings(
            [item.id for item in listings], since=now - timedelta(hours=48)
        ):
            colour = reading.colour
            if not colour:
                listing = next((item for item in listings if item.id == reading.listing_id), None)
                colour = listing.colour if listing else None
            if colour:
                counts[colour] = counts.get(colour, 0) + 1
        return [c for c, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]

    def get_history(
        self, variant_id: int, colour: str | None = None, days: int = 90, now=None
    ) -> dict:
        """Price history grouped per listing (store + colour + URL), oldest first."""
        now = now or datetime.now(UTC)
        listings = self.listings.for_variant(variant_id)
        by_listing = {item.id: item for item in listings}
        series: dict[tuple, dict] = {}
        for reading in self.readings.list_for_listings(
            [item.id for item in listings], since=now - timedelta(days=days)
        ):
            listing = by_listing.get(reading.listing_id)
            if listing is None:
                continue
            effective_colour = reading.colour or listing.colour
            if colour and (not effective_colour or effective_colour.lower() != colour.lower()):
                continue
            store = self.stores.by_id(listing.store_id)
            key = (store.name if store else None, effective_colour, listing.product_url)
            bucket = series.setdefault(
                key,
                {
                    "store": key[0],
                    "colour": effective_colour,
                    "product_url": listing.product_url,
                    "points": [],
                },
            )
            bucket["points"].append(
                {
                    "observed_at": as_utc(reading.observed_at),
                    "price": reading.price,
                    "mrp": reading.mrp,
                    "in_stock": reading.in_stock,
                    "seller": reading.seller,
                    "source": reading.source,
                    "status": reading.status,
                }
            )
        return {"variant_id": variant_id, "days": days, "series": list(series.values())}


# --- module-level convenience wrappers (back-compat for older callers) ---


def find_variant(db, parsed, extraction=None):
    return PriceService(db).find_variant(parsed)


def record_extraction(db, extraction: Extraction, store_name: str):
    return PriceService(db).record_extraction(extraction, store_name)
