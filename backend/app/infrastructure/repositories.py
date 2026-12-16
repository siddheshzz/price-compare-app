"""Repositories: all SQLAlchemy querying in one place.

Application services talk to these instead of scattering `db.query(...)`
calls. Swapping storage later means rewriting only this module.
"""

from datetime import timedelta

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from ..domain.consensus import as_utc
from ..domain.constants import CommunityStatus, ListingMatch, ReadingStatus
from .models import CommunitySubmission, Listing, Product, Reading, Store, Variant, utcnow

# Listings shown to users and re-fetched by refresh. NULL = legacy row created
# before match verification existed; those were curated by hand, so trusted.
VISIBLE_MATCH = (ListingMatch.AUTO_APPROVED, ListingMatch.APPROVED)


def _visible_filter():
    return or_(Listing.match_status.is_(None), Listing.match_status.in_(VISIBLE_MATCH))


class VariantRepository:
    def __init__(self, db):
        self.db = db

    def all(self):
        return self.db.query(Variant).all()

    def by_id(self, variant_id):
        return self.db.get(Variant, variant_id)

    def find_matching(self, parsed):
        """Exact model+storage; RAM/colour wildcard when catalogue value is None.

        If the title gives no RAM but the catalogue sells this storage in more
        than one RAM size (8+256 and 12+256), the title is ambiguous: prefer a
        RAM-agnostic variant, else return None rather than guess."""
        candidates = []
        for v in self.db.query(Variant).filter(Variant.storage_gb == parsed.storage_gb).all():
            if v.product.model != parsed.model or v.product.brand != parsed.brand:
                continue
            if v.ram_gb is not None and parsed.ram_gb is not None and v.ram_gb != parsed.ram_gb:
                continue
            if v.colour and parsed.colour and v.colour.lower() != parsed.colour.lower():
                continue
            candidates.append(v)
        if parsed.ram_gb is not None:
            exact = [v for v in candidates if v.ram_gb == parsed.ram_gb]
            if exact:
                return exact[0]
        if len({v.ram_gb for v in candidates}) > 1:
            return next((v for v in candidates if v.ram_gb is None), None)
        return candidates[0] if candidates else None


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

    def by_id(self, listing_id):
        return self.db.get(Listing, listing_id)

    def find(self, *, variant_id, store_id, product_url):
        return (
            self.db.query(Listing)
            .filter_by(variant_id=variant_id, store_id=store_id, product_url=product_url)
            .first()
        )

    def get_or_create(
        self,
        *,
        variant_id,
        store_id,
        product_url,
        external_product_id=None,
        colour=None,
        title=None,
    ):
        """Return (listing, created). Race-safe: a unique index on
        (variant_id, store_id, product_url) turns a concurrent duplicate insert
        into an IntegrityError, after which the winner's row is re-read."""
        listing = self.find(variant_id=variant_id, store_id=store_id, product_url=product_url)
        if listing:
            if colour and not listing.colour:
                listing.colour = colour  # backfill on first coloured observation
            if title:
                listing.title = title
            return listing, False
        listing = Listing(
            variant_id=variant_id,
            store_id=store_id,
            product_url=product_url,
            external_product_id=external_product_id,
            colour=colour,
            title=title,
        )
        self.db.add(listing)
        try:
            self.db.flush()
        except IntegrityError:
            # Another process inserted the same listing first. Nothing else is
            # pending at this point (readings commit individually), so a plain
            # rollback is safe and portable (SQLite savepoints are unreliable).
            self.db.rollback()
            listing = self.find(variant_id=variant_id, store_id=store_id, product_url=product_url)
            return listing, False
        return listing, True

    def set_match(self, listing, status, score=None, reasons=None):
        listing.match_status = status
        if score is not None:
            listing.match_score = score
        if reasons is not None:
            listing.match_reasons = str(reasons)[:500]
        self.db.commit()

    def enabled(self, limit=None):
        """Listings the refresh job re-fetches: enabled and verified."""
        q = self.db.query(Listing).filter(Listing.enabled.is_(True), _visible_filter())
        return q.all() if limit is None else q.limit(limit).all()

    def for_variant(self, variant_id, visible_only=True):
        q = self.db.query(Listing).filter_by(variant_id=variant_id)
        if visible_only:
            q = q.filter(_visible_filter())
        return q.all()

    def pending_review(self):
        return (
            self.db.query(Listing)
            .filter_by(match_status=ListingMatch.PENDING_REVIEW)
            .order_by(Listing.id.desc())
            .all()
        )

    def for_product(self, product_id):
        return (
            self.db.query(Listing)
            .join(Variant, Variant.id == Listing.variant_id)
            .filter(Variant.product_id == product_id)
            .all()
        )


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

    def peer_accepted_prices(self, *, variant_id, exclude_store_id, days=7):
        """Newest accepted price of each *other* store's verified listing for
        this variant (last `days` days): the cross-store sanity anchor."""
        since = utcnow() - timedelta(days=days)
        prices = []
        listings = (
            self.db.query(Listing)
            .filter(Listing.variant_id == variant_id, Listing.store_id != exclude_store_id)
            .filter(_visible_filter())
            .all()
        )
        for listing in listings:
            row = (
                self.db.query(Reading.price, Reading.observed_at)
                .filter_by(listing_id=listing.id, status=ReadingStatus.ACCEPTED)
                .filter(Reading.price.isnot(None))
                .order_by(Reading.observed_at.desc())
                .first()
            )
            if row and as_utc(row[1]) >= since:
                prices.append(row[0])
        return prices

    def latest(self, listing_id):
        return (
            self.db.query(Reading)
            .filter_by(listing_id=listing_id)
            .order_by(Reading.observed_at.desc())
            .first()
        )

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
        return self.db.query(Product).order_by(Product.id).all()

    def by_id(self, product_id):
        return self.db.get(Product, product_id)

    def find(self, brand, model):
        brand, model = brand.strip().lower(), model.strip().lower()
        for p in self.db.query(Product).all():
            if p.brand.lower() == brand and p.model.lower() == model:
                return p
        return None

    def brand_model_pairs(self):
        return [(p.brand, p.model) for p in self.db.query(Product).all()]
