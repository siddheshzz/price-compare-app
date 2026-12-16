"""Application service: recording extractions and building comparisons.

Depends on domain (matching/validation) + infrastructure repositories.
Knows nothing about HTTP frameworks or concrete retailers.
"""

import re
from datetime import UTC, datetime, timedelta

from ..domain.consensus import as_utc
from ..domain.constants import (
    PHONE_RAM_RANGE_GB,
    PHONE_STORAGE_SIZES_GB,
    CatalogueSource,
    Category,
    CoverageReason,
    DiscoveryState,
    ListingMatch,
    ReadingStatus,
)
from ..domain.extraction import Extraction
from ..domain.listing_match import assess_listing
from ..domain.matching import ACCESSORY_WORDS, BAD_CONDITION_WORDS
from ..domain.validation import validate
from ..infrastructure.models import Variant, utcnow
from ..infrastructure.repositories import (
    ListingRepository,
    ProductRepository,
    ReadingRepository,
    StoreRepository,
    VariantRepository,
)
from .catalogue_matcher import CatalogueMatcher


class ListingRejected(ValueError):
    """The page was rejected as the wrong product (by validation or an admin);
    no reading is recorded and discovery never re-adds it."""


class PriceService:
    def __init__(self, db):
        self.db = db
        self.variants = VariantRepository(db)
        self.stores = StoreRepository(db)
        self.listings = ListingRepository(db)
        self.readings = ReadingRepository(db)
        self._matcher = None

    @property
    def matcher(self) -> CatalogueMatcher:
        if self._matcher is None:
            self._matcher = CatalogueMatcher(self.db)
        return self._matcher

    def parse(self, title: str):
        return self.matcher.parse(title)

    def find_variant(self, parsed):
        return self.variants.find_matching(parsed)

    def variant_for_title(self, title: str):
        return self.variants.find_matching(self.parse(title))

    def new_variant_spec(self, parsed, title: str):
        """(product, storage_gb, ram_gb) when a store title shows a size of a
        catalogue phone that we do not list yet, else None. Strict: exact
        catalogue model + brand, a real storage size, sane RAM, and no
        accessory / refurbished wording."""
        if parsed.model is None or parsed.storage_gb is None or not parsed.brand:
            return None
        product = ProductRepository(self.db).find(parsed.brand, parsed.model)
        if product is None or (product.category or Category.PHONE) != Category.PHONE:
            return None
        if parsed.storage_gb not in PHONE_STORAGE_SIZES_GB:
            return None
        low, high = PHONE_RAM_RANGE_GB
        if parsed.ram_gb is not None and not low <= parsed.ram_gb <= high:
            return None
        text = (title or "").lower()
        if any(w in text for w in BAD_CONDITION_WORDS):
            return None
        if re.search(r"\b(" + "|".join(ACCESSORY_WORDS) + r")\b", text):
            return None
        return product, parsed.storage_gb, parsed.ram_gb

    def is_known_or_new_variant(self, title: str) -> bool:
        parsed = self.parse(title)
        return (
            self.variants.find_matching(parsed) is not None
            or self.new_variant_spec(parsed, title) is not None
        )

    def variant_key(self, title: str):
        """Comparable identity of the phone a title describes (for checking
        that a product page shows the same variant as its search card)."""
        p = self.parse(title)
        return (p.brand, p.model, p.storage_gb, p.ram_gb) if p.model and p.storage_gb else None

    def _create_variant(self, product, storage_gb, ram_gb):
        variant = Variant(
            product_id=product.id,
            storage_gb=storage_gb,
            ram_gb=ram_gb,
            colour=None,
            source=CatalogueSource.DISCOVERED,
        )
        self.db.add(variant)
        self.db.commit()
        return variant

    def record_extraction(
        self,
        extraction: Extraction,
        store_name: str,
        *,
        page_confirmed: bool = False,
        allow_new_variant: bool = False,
    ):
        """Validate + append one reading. For a new (or still pending) listing,
        also score whether the page really is the catalogue product.

        page_confirmed: the data came from the product page itself (not only a
        search-result card), which is stronger evidence of the exact variant.
        """
        store = self.stores.by_name(store_name)
        if not store:
            raise ValueError(f"unknown store: {store_name}")
        parsed = self.parse(extraction.title)
        colour = extraction.colour or parsed.colour
        variant = self.variants.find_matching(parsed)
        if variant is None and allow_new_variant and extraction.price is not None:
            # A store sells a RAM/storage combination we do not list yet
            # (e.g. 16 GB + 512 GB): add it so users can pick it.
            spec = self.new_variant_spec(parsed, extraction.title)
            if spec is not None:
                variant = self._create_variant(*spec)
        if variant is None:
            raise ValueError(f"no catalogue variant matches title: {extraction.title!r}")

        listing, created = self.listings.get_or_create(
            variant_id=variant.id,
            store_id=store.id,
            product_url=extraction.product_url,
            external_product_id=extraction.external_product_id,
            colour=colour,
            title=extraction.title,
        )
        if listing.match_status == ListingMatch.REJECTED:
            raise ListingRejected(f"listing {listing.id} was rejected as the wrong product")
        result = validate(
            extraction,
            variant_brand=variant.product.brand,
            variant_model=variant.product.model,
            variant_storage_gb=variant.storage_gb,
            variant_ram_gb=variant.ram_gb,
            variant_colour=variant.colour,
            reference_price=variant.reference_price,
            previous_price=self.readings.previous_accepted_price(listing.id),
            patterns=self.matcher.patterns,
        )
        reading = self.readings.add(
            listing_id=listing.id,
            extraction=extraction,
            status=result.status,
            reason="; ".join(result.reasons) or None,
            colour=colour,
        )
        listing.last_checked_at = utcnow()
        # Score new listings (and pending ones, as more stores report prices).
        # Legacy listings (match_status NULL, existed before this feature) keep
        # their trusted status; admin decisions and auto-approvals are sticky.
        if created or listing.match_status == ListingMatch.PENDING_REVIEW:
            assessment = assess_listing(
                reading_status=result.status,
                validation_reasons=result.reasons,
                brand_in_title=self.matcher.brand_in_title(extraction.title, variant.product.brand),
                variant_ram_gb=variant.ram_gb,
                title_ram_gb=parsed.ram_gb,
                page_confirmed=page_confirmed,
                price=extraction.price,
                peer_prices=self.readings.peer_accepted_prices(
                    variant_id=variant.id, exclude_store_id=store.id
                ),
                reference_price=variant.reference_price,
            )
            self.listings.set_match(
                listing, assessment.status, assessment.score, assessment.reason_text
            )
        else:
            self.db.commit()
        reading.listing_match = listing.match_status  # transient, for summaries
        return reading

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
                    "store_website": store.website if store else None,
                    # last automatic check of this store failed (blocked/changed
                    # page): explains why a price is stale
                    "store_check_failed": bool(store and store.last_error),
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

    def get_coverage(self, variant_id: int, now=None) -> list[dict]:
        """Every store WITHOUT a price row for this variant, with the reason,
        so the UI can say "not found" / "blocked" instead of silently hiding it."""
        now = now or datetime.now(UTC)
        variant = self.variants.by_id(variant_id)
        if variant is None:
            return []
        shown = {r["store"] for r in self.get_compare(variant_id, now=now)}
        product = variant.product
        searched = product.discovery_state in (DiscoveryState.DONE, DiscoveryState.FAILED)
        searching = product.discovery_state in (DiscoveryState.QUEUED, DiscoveryState.RUNNING)
        by_store: dict[int, list] = {}
        for listing in self.listings.for_variant(variant_id, visible_only=False):
            by_store.setdefault(listing.store_id, []).append(listing)
        out = []
        for store in self.stores.all():
            if store.name in shown:
                continue
            listings = by_store.get(store.id, [])
            statuses = {item.match_status for item in listings}
            visible = [
                item
                for item in listings
                if item.match_status in (None, ListingMatch.AUTO_APPROVED, ListingMatch.APPROVED)
            ]
            detail = None
            if not store.automation_works:
                reason = CoverageReason.NOT_SUPPORTED
            elif ListingMatch.PENDING_REVIEW in statuses:
                reason = CoverageReason.IN_REVIEW
            elif visible:
                reason = CoverageReason.NO_RECENT_PRICE
                detail = store.last_error
            elif searching or (not searched and not listings):
                reason = CoverageReason.NOT_SEARCHED
            else:
                reason = CoverageReason.NOT_FOUND
                if ListingMatch.REJECTED in statuses:
                    detail = "only wrong products found (look-alikes, accessories, refurbished)"
                elif store.last_error:
                    detail = store.last_error
            out.append(
                {
                    "store": store.name,
                    "store_website": store.website,
                    "reason": reason,
                    "detail": (detail or "")[:160] or None,
                }
            )
        return out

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
                    "store_website": store.website if store else None,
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
