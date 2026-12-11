"""Consensus Hybrid (AGENT.md §6): community observations -> consensus price.

Rules implemented (basic, POC-level):
- one vote per contributor (their latest observation per variant+store)
- duplicate = same contributor + variant + store + price within 24h -> rejected
- observations older than 48h expire and are excluded
- consensus price = median of per-contributor latest prices
- disputed when no price is agreed by a majority and prices conflict (spread > 5%)
- suspicious prices (>40% below / >10% above a reference or the existing
  median of >=2 observations) are rejected at submission time
Community consensus is NOT retailer verification — always labelled as such.
"""
from datetime import datetime, timedelta, timezone
from statistics import median

from .models import CommunitySubmission, Store, Variant

EXPIRY = timedelta(hours=48)
DUPLICATE_WINDOW = timedelta(hours=24)


def _as_utc(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def expire_old(db, now=None) -> None:
    now = now or datetime.now(timezone.utc)
    for s in db.query(CommunitySubmission).filter(
            CommunitySubmission.status == "accepted").all():
        if _as_utc(s.submitted_at) < now - EXPIRY:
            s.status = "expired"
    db.commit()


def submit(db, *, variant_id, store_id, price, contributor, product_url=None,
           seller=None, in_stock=True, now=None) -> CommunitySubmission:
    now = now or datetime.now(timezone.utc)
    variant = db.get(Variant, variant_id)
    store = db.get(Store, store_id)
    if not variant or not store:
        raise ValueError("unknown variant_id or store_id")
    if price is None or price <= 0:
        raise ValueError("price must be positive")
    contributor = (contributor or "anonymous").strip().lower()

    def make(status, reason=None):
        s = CommunitySubmission(variant_id=variant_id, store_id=store_id, price=price,
                                product_url=product_url, seller=seller,
                                in_stock=bool(in_stock), contributor=contributor,
                                submitted_at=now, status=status)
        db.add(s)
        db.commit()
        db.refresh(s)
        s._reason = reason  # transient, not a column
        return s

    # duplicate: same person, same variant+store+price, within 24h
    dup = (db.query(CommunitySubmission)
           .filter_by(variant_id=variant_id, store_id=store_id, price=price,
                      contributor=contributor)
           .order_by(CommunitySubmission.submitted_at.desc()).first())
    if dup and _as_utc(dup.submitted_at) > now - DUPLICATE_WINDOW:
        return make("rejected", "duplicate submission")

    # suspicious vs catalogue reference price, if one is known
    ref = variant.reference_price
    if ref and (price < 0.6 * ref or price > 1.1 * ref):
        return make("rejected", "suspicious price vs reference")

    # suspicious vs existing median consensus (>=2 active observations)
    existing = active_submissions(db, variant_id, store_id, now)
    if len(existing) >= 2:
        med = median([s.price for s in _one_vote_per_contributor(existing)])
        if med and (price < 0.6 * med or price > 1.1 * med):
            return make("rejected", "suspicious price vs consensus median")

    return make("accepted")


def active_submissions(db, variant_id, store_id, now=None):
    now = now or datetime.now(timezone.utc)
    return [s for s in db.query(CommunitySubmission)
            .filter_by(variant_id=variant_id, store_id=store_id, status="accepted")
            .all() if _as_utc(s.submitted_at) > now - EXPIRY]


def _one_vote_per_contributor(submissions):
    latest = {}
    for s in sorted(submissions, key=lambda s: _as_utc(s.submitted_at)):
        latest[s.contributor or "anonymous"] = s
    return list(latest.values())


def compute_consensus(submissions, now=None, expiry=EXPIRY) -> dict:
    now = now or datetime.now(timezone.utc)
    fresh = [s for s in submissions
             if s.status == "accepted" and _as_utc(s.submitted_at) > now - expiry]
    votes = _one_vote_per_contributor(fresh)
    if not votes:
        return {"consensus_price": None, "observations": 0, "agreeing": 0,
                "confidence": "none", "status": "no_data",
                "last_reported_at": None, "label": "Community-reported"}
    prices = [v.price for v in votes]
    consensus_price = int(median(prices))
    agreeing = sum(1 for p in prices if p == consensus_price)
    total = len(prices)
    spread = (max(prices) - min(prices)) / consensus_price if consensus_price else 0
    disputed = total >= 2 and agreeing * 2 <= total and spread > 0.05
    if agreeing >= 3 and agreeing / total >= 0.66:
        confidence = "high"
    elif agreeing >= 2:
        confidence = "medium"
    elif total == 1:
        confidence = "low"
    else:
        confidence = "low"
    return {"consensus_price": consensus_price, "observations": total,
            "agreeing": agreeing, "confidence": confidence,
            "status": "disputed" if disputed else "ok",
            "last_reported_at": max(_as_utc(v.submitted_at) for v in votes),
            "label": "Community-reported"}


def consensus_for(db, variant_id, store_id=None, now=None) -> list[dict]:
    """Consensus per store (or all stores) for a variant."""
    now = now or datetime.now(timezone.utc)
    expire_old(db, now)
    q = db.query(CommunitySubmission).filter_by(variant_id=variant_id, status="accepted")
    if store_id:
        q = q.filter_by(store_id=store_id)
    by_store: dict = {}
    for s in q.all():
        by_store.setdefault(s.store_id, []).append(s)
    out = []
    for sid, subs in by_store.items():
        store = db.get(Store, sid)
        c = compute_consensus(subs, now)
        c["store"] = store.name if store else None
        c["store_id"] = sid
        out.append(c)
    return out
