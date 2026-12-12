"""Repositories: all SQLAlchemy querying in one place.

Application services talk to these instead of scattering `db.query(...)`
calls. Swapping storage later means rewriting only this module.
"""

from ..domain.consensus import as_utc
from ..domain.constants import CommunityStatus, ReadingStatus
from .models import CommunitySubmission, Listing, Product, Reading, Store, Variant, utcnow


class VariantRepository:
    def __init__(self, db):
        self.db = db

    def all(self):
        return self.db.query(Variant).all()

    def by_id(self, variant_id):
        return self.db.get(Variant, variant_id)

    def find_matching(self, parsed):
        """Exact model+storage; RAM/colour wildcard when catalogue value is None."""
        for v in self.db.query(Variant).filter(Variant.storage_gb == parsed.storage_gb).all():
            if v.product.model != parsed.model or v.product.brand != parsed.brand:
                continue
            if v.ram_gb is not None and parsed.ram_gb is not None and v.ram_gb != parsed.ram_gb:
                continue
            if v.colour and parsed.colour and v.colour.lower() != parsed.colour.lower():
                continue
            return v
        return None


class StoreRepository:
    def __init__(self, db):
        self.db = db

    def all(self):
        return self.db.query(Store).all()

    def by_id(self, store_id):
        return self.db.get(Store, store_id)

    def by_name(self, name):
        return self.db.query(Store).filter_by(name=name).first()

    def mark_success(self, store):
        store.last_success_at = utcnow()
        store.last_error = None
        self.db.commit()

    def mark_error(self, store, message):
        store.last_error = str(message)[:300]
        self.db.commit()


class ListingRepository:
    def __init__(self, db):
        self.db = db

    def get_or_create(
        self, *, variant_id, store_id, product_url, external_product_id=None, colour=None
    ):
        listing = (
            self.db.query(Listing)
            .filter_by(variant_id=variant_id, store_id=store_id, product_url=product_url)
            .first()
        )
        if not listing:
            listing = Listing(
                variant_id=variant_id,
                store_id=store_id,
                product_url=product_url,
                external_product_id=external_product_id,
            )
            listing.colour = colour
            self.db.add(listing)
            self.db.flush()
        elif colour and not listing.colour:
            listing.colour = colour  # backfill on first coloured observation
        return listing

    def enabled(self, limit=None):
        q = self.db.query(Listing).filter_by(enabled=True)
        return q.all() if limit is None else q.limit(limit).all()

    def for_variant(self, variant_id):
        return self.db.query(Listing).filter_by(variant_id=variant_id).all()


class ReadingRepository:
    def __init__(self, db):
        self.db = db

    def add(self, *, listing_id, extraction, status, reason=None, colour=None):
        reading = Reading(
            listing_id=listing_id,
            price=extraction.price,
            mrp=extraction.mrp,
            in_stock=extraction.in_stock,
            seller=extraction.seller,
            colour=colour,
            source=extraction.source,
            status=status,
            observed_at=extraction.observed_at,
            reason=reason,
        )
        self.db.add(reading)
        self.db.commit()
        self.db.refresh(reading)
        return reading

    def previous_accepted_price(self, listing_id):
        row = (
            self.db.query(Reading.price)
            .filter_by(listing_id=listing_id, status=ReadingStatus.ACCEPTED)
            .filter(Reading.price.isnot(None))
            .order_by(Reading.observed_at.desc())
            .first()
        )
        return row[0] if row else None

    def latest_per_listing(self, listings, colour=None):
        pairs = []
        for listing in listings:
            q = (
                self.db.query(Reading)
                .filter_by(listing_id=listing.id)
                .order_by(Reading.observed_at.desc())
            )
            if colour:
                # Latest reading OF THAT COLOUR (a listing may carry several
                # colours, e.g. Apple's shared buy-page URL).
                latest = next(
                    (
                        r
                        for r in q.all()
                        if (r.colour or listing.colour or "").lower() == colour.lower()
                    ),
                    None,
                )
            else:
                latest = q.first()
            if latest:
                pairs.append((listing, latest))
        return pairs

    def list_for_listings(self, listing_ids, since=None):
        """All readings for the given listings, oldest first (for history)."""
        if not listing_ids:
            return []
        q = (
            self.db.query(Reading)
            .filter(Reading.listing_id.in_(listing_ids))
            .order_by(Reading.observed_at.asc())
        )
        if since is not None:
            q = q.filter(Reading.observed_at >= since)
        return q.all()


class CommunityRepository:
    def __init__(self, db):
        self.db = db

    def add(self, submission):
        self.db.add(submission)
        self.db.commit()
        self.db.refresh(submission)
        return submission

    def latest_duplicate_candidate(self, *, variant_id, store_id, price, contributor):
        return (
            self.db.query(CommunitySubmission)
            .filter_by(
                variant_id=variant_id, store_id=store_id, price=price, contributor=contributor
            )
            .order_by(CommunitySubmission.submitted_at.desc())
            .first()
        )

    def accepted(self, variant_id, store_id=None):
        q = self.db.query(CommunitySubmission).filter_by(
            variant_id=variant_id, status=CommunityStatus.ACCEPTED
        )
        if store_id:
            q = q.filter_by(store_id=store_id)
        return q.all()

    def all_for_variant(self, variant_id):
        return (
            self.db.query(CommunitySubmission)
            .filter_by(variant_id=variant_id)
            .order_by(CommunitySubmission.submitted_at.desc())
            .all()
        )

    def expire_old(self, cutoff):
        changed = False
        for s in (
            self.db.query(CommunitySubmission).filter_by(status=CommunityStatus.ACCEPTED).all()
        ):
            if as_utc(s.submitted_at) < cutoff:
                s.status = CommunityStatus.EXPIRED
                changed = True
        if changed:
            self.db.commit()


class ProductRepository:
    def __init__(self, db):
        self.db = db

    def all(self):
        return self.db.query(Product).all()
