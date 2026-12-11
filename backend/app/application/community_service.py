"""Application service: Consensus Hybrid submissions (AGENT.md §6).

DB-facing half of consensus (validation against catalogue/reference/median,
duplicate detection, expiry). The pure calculation is domain.consensus.
Community consensus is NOT retailer verification — always labelled as such.
"""

from datetime import UTC, datetime, timedelta
from statistics import median

from ..domain.consensus import EXPIRY, as_utc, compute_consensus, one_vote_per_contributor
from ..domain.constants import CommunityStatus
from ..infrastructure.models import CommunitySubmission
from ..infrastructure.repositories import CommunityRepository, StoreRepository, VariantRepository

DUPLICATE_WINDOW = timedelta(hours=24)


class CommunityService:
    def __init__(self, db):
        self.db = db
        self.submissions = CommunityRepository(db)
        self.variants = VariantRepository(db)
        self.stores = StoreRepository(db)

    def expire_old(self, now=None) -> None:
        now = now or datetime.now(UTC)
        self.submissions.expire_old(now - EXPIRY)

    def active_submissions(self, variant_id, store_id, now=None):
        now = now or datetime.now(UTC)
        return [
            s
            for s in self.submissions.accepted(variant_id, store_id)
            if as_utc(s.submitted_at) > now - EXPIRY
        ]

    def submit(
        self,
        *,
        variant_id,
        store_id,
        price,
        contributor,
        product_url=None,
        seller=None,
        in_stock=True,
        now=None,
    ) -> CommunitySubmission:
        now = now or datetime.now(UTC)
        variant = self.variants.by_id(variant_id)
        store = self.stores.by_id(store_id)
        if not variant or not store:
            raise ValueError("unknown variant_id or store_id")
        if price is None or price <= 0:
            raise ValueError("price must be positive")
        contributor = (contributor or "anonymous").strip().lower()

        def make(status, reason=None):
            s = CommunitySubmission(
                variant_id=variant_id,
                store_id=store_id,
                price=price,
                product_url=product_url,
                seller=seller,
                in_stock=bool(in_stock),
                contributor=contributor,
                submitted_at=now,
                status=status,
            )
            self.submissions.add(s)
            s._reason = reason  # transient, not a column
            return s

        dup = self.submissions.latest_duplicate_candidate(
            variant_id=variant_id, store_id=store_id, price=price, contributor=contributor
        )
        if dup and as_utc(dup.submitted_at) > now - DUPLICATE_WINDOW:
            return make(CommunityStatus.REJECTED, "duplicate submission")

        ref = variant.reference_price
        if ref and (price < 0.6 * ref or price > 1.1 * ref):
            return make(CommunityStatus.REJECTED, "suspicious price vs reference")

        existing = self.active_submissions(variant_id, store_id, now)
        if len(existing) >= 2:
            med = median([s.price for s in one_vote_per_contributor(existing)])
            if med and (price < 0.6 * med or price > 1.1 * med):
                return make(CommunityStatus.REJECTED, "suspicious price vs consensus median")
        return make(CommunityStatus.ACCEPTED)

    def consensus_for(self, variant_id, store_id=None, now=None) -> list[dict]:
        now = now or datetime.now(UTC)
        self.expire_old(now)
        by_store: dict = {}
        for s in self.submissions.accepted(variant_id, store_id):
            by_store.setdefault(s.store_id, []).append(s)
        out = []
        for sid, subs in by_store.items():
            store = self.stores.by_id(sid)
            c = compute_consensus(subs, now)
            c["store"] = store.name if store else None
            c["store_id"] = sid
            out.append(c)
        return out

    def list_submissions(self, variant_id, now=None):
        self.expire_old(now)
        return self.submissions.all_for_variant(variant_id)


# --- module-level wrappers (back-compat) ---


def submit(db, **kwargs) -> CommunitySubmission:
    return CommunityService(db).submit(**kwargs)


def consensus_for(db, variant_id, store_id=None, now=None) -> list[dict]:
    return CommunityService(db).consensus_for(variant_id, store_id, now)


def expire_old(db, now=None) -> None:
    CommunityService(db).expire_old(now)


def active_submissions(db, variant_id, store_id, now=None):
    return CommunityService(db).active_submissions(variant_id, store_id, now)


__all__ = ["CommunityService", "submit", "consensus_for", "expire_old", "active_submissions"]
