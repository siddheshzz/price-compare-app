"""Pure consensus calculation (AGENT.md §6). DB submission handling lives in
application.community_service; this module only computes over observations
(objects with .price/.contributor/.submitted_at/.status attributes).
"""
from datetime import datetime, timedelta, timezone
from statistics import median

EXPIRY = timedelta(hours=48)


def as_utc(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def one_vote_per_contributor(submissions):
    latest = {}
    for s in sorted(submissions, key=lambda s: as_utc(s.submitted_at)):
        latest[s.contributor or "anonymous"] = s
    return list(latest.values())


def compute_consensus(submissions, now=None, expiry=EXPIRY) -> dict:
    now = now or datetime.now(timezone.utc)
    fresh = [s for s in submissions
             if s.status == "accepted" and as_utc(s.submitted_at) > now - expiry]
    votes = one_vote_per_contributor(fresh)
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
    else:
        confidence = "low"
    return {"consensus_price": consensus_price, "observations": total,
            "agreeing": agreeing, "confidence": confidence,
            "status": "disputed" if disputed else "ok",
            "last_reported_at": max(as_utc(v.submitted_at) for v in votes),
            "label": "Community-reported"}
