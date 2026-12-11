"""Consensus Hybrid tests (AGENT.md §6/§13). All sample observations here are
test data created inside the test DB — never presented as live community data.
"""

from datetime import UTC, datetime, timedelta

from app.consensus import submit
from app.models import Variant

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


def _ids(db):
    v = db.query(Variant).filter_by(storage_gb=256).first()
    # plain Galaxy S25 256 variant:
    v = next(
        v
        for v in db.query(Variant).all()
        if v.product.model == "Galaxy S25" and v.storage_gb == 256
    )
    from app.models import Store

    store = db.query(Store).filter_by(name="Croma").first()
    return v.id, store.id


def sub(db, who, price, when=NOW, **kw):
    vid, sid = _ids(db)
    return submit(db, variant_id=vid, store_id=sid, price=price, contributor=who, now=when, **kw)


def test_consensus_example_from_spec(db):
    sub(db, "user-a", 74999)
    sub(db, "user-b", 74999)
    sub(db, "user-c", 75499)
    vid, sid = _ids(db)
    from app.consensus import consensus_for

    [c] = consensus_for(db, vid, sid, now=NOW)
    assert c["consensus_price"] == 74999 and c["observations"] == 3 and c["agreeing"] == 2
    assert (
        c["confidence"] == "medium" and c["status"] == "ok" and c["label"] == "Community-reported"
    )


def test_one_person_cannot_inflate_confidence(db):
    for _i in range(3):
        sub(db, "user-a", 74999, when=NOW + timedelta(hours=_i))
    vid, sid = _ids(db)
    from app.consensus import consensus_for

    [c] = consensus_for(db, vid, sid, now=NOW + timedelta(hours=3))
    assert c["observations"] == 1 and c["confidence"] == "low"


def test_duplicate_submission_rejected(db):
    assert sub(db, "user-a", 74999).status == "accepted"
    assert sub(db, "user-a", 74999, when=NOW + timedelta(hours=1)).status == "rejected"


def test_disputed_when_conflicting(db):
    sub(db, "user-a", 70000)
    sub(db, "user-b", 90000)
    vid, sid = _ids(db)
    from app.consensus import consensus_for

    [c] = consensus_for(db, vid, sid, now=NOW)
    assert c["status"] == "disputed"


def test_expired_observations_excluded(db):
    sub(db, "user-a", 74999, when=NOW - timedelta(hours=72))
    sub(db, "user-b", 74999, when=NOW - timedelta(hours=1))
    vid, sid = _ids(db)
    from app.consensus import consensus_for

    [c] = consensus_for(db, vid, sid, now=NOW)
    assert c["observations"] == 1


def test_suspicious_price_rejected_vs_median(db):
    sub(db, "user-a", 75000)
    sub(db, "user-b", 75000)
    assert sub(db, "user-c", 30000).status == "rejected"  # >40% below median


def test_unknown_variant_rejected(db):
    import pytest

    vid, sid = _ids(db)
    with pytest.raises(ValueError):
        submit(db, variant_id=999999, store_id=sid, price=100, contributor="x", now=NOW)
