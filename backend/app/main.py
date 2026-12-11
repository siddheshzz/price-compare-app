from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import models
from .catalogue import seed_catalogue
from .database import SessionLocal, get_db, init_db
from .services import record_extraction
from .validation import Extraction

app = FastAPI(title="Indian Smartphone Price Comparison — POC")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])

init_db()
_db = SessionLocal()
seed_catalogue(_db)
_db.close()

import os as _os
if _os.environ.get("ENABLE_SCHEDULER") == "1":
    from .scheduler import start_scheduler
    start_scheduler()


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/catalogue")
def catalogue(db: Session = Depends(get_db)):
    out = []
    for p in db.query(models.Product).all():
        out.append({
            "id": p.id, "brand": p.brand, "model": p.model,
            "variants": [{"id": v.id, "ram_gb": v.ram_gb, "storage_gb": v.storage_gb,
                           "colour": v.colour} for v in p.variants],
        })
    return out


@app.get("/stores")
def stores(db: Session = Depends(get_db)):
    return [{"id": s.id, "name": s.name, "acquisition_method": s.acquisition_method,
             "automation_works": s.automation_works,
             "last_success_at": s.last_success_at, "last_error": s.last_error}
            for s in db.query(models.Store).all()]


class ReadingIn(BaseModel):
    title: str
    price: int | None = None
    mrp: int | None = None
    in_stock: bool | None = None
    seller: str | None = None
    condition: str = "new"
    source: str = "manual_test"
    store: str = Field(description="retailer name, e.g. Amazon.in")
    product_url: str = ""
    external_product_id: str | None = None


@app.post("/readings")
def create_reading(payload: ReadingIn, db: Session = Depends(get_db)):
    extraction = Extraction(
        title=payload.title, price=payload.price, mrp=payload.mrp,
        in_stock=payload.in_stock, seller=payload.seller,
        condition=payload.condition, source=payload.source,
        product_url=payload.product_url,
        external_product_id=payload.external_product_id,
    )
    try:
        reading = record_extraction(db, extraction, payload.store)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {"id": reading.id, "status": reading.status, "reason": reading.reason,
            "price": reading.price}


def _as_utc(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class DiscoverIn(BaseModel):
    query: str = "Samsung Galaxy S25 256GB"
    fetch_products: bool = True


@app.post("/discover/amazon")
def discover_amazon(payload: DiscoverIn, db: Session = Depends(get_db)):
    from .discovery import discover_amazon as run
    return run(db, payload.query, payload.fetch_products)


@app.post("/discover/flipkart")
def discover_flipkart(payload: DiscoverIn, db: Session = Depends(get_db)):
    from .discovery import discover_flipkart as run
    return run(db, payload.query, payload.fetch_products)


class CommunityIn(BaseModel):
    variant_id: int
    store_id: int
    price: int
    contributor: str = "anonymous"
    product_url: str | None = None
    seller: str | None = None
    in_stock: bool = True


@app.post("/community/submissions")
def create_community_submission(payload: CommunityIn, db: Session = Depends(get_db)):
    from .consensus import submit
    try:
        s = submit(db, variant_id=payload.variant_id, store_id=payload.store_id,
                   price=payload.price, contributor=payload.contributor,
                   product_url=payload.product_url, seller=payload.seller,
                   in_stock=payload.in_stock)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {"id": s.id, "status": s.status, "reason": getattr(s, "_reason", None)}


@app.get("/community/consensus")
def community_consensus(variant_id: int, store_id: int | None = None,
                        db: Session = Depends(get_db)):
    from .consensus import consensus_for
    return consensus_for(db, variant_id, store_id)


@app.get("/community/submissions")
def community_submissions(variant_id: int, db: Session = Depends(get_db)):
    from .consensus import expire_old
    expire_old(db)
    rows = (db.query(models.CommunitySubmission)
            .filter_by(variant_id=variant_id)
            .order_by(models.CommunitySubmission.submitted_at.desc()).all())
    return [{"id": s.id, "store_id": s.store_id, "price": s.price,
             "contributor": s.contributor, "seller": s.seller,
             "product_url": s.product_url, "in_stock": s.in_stock,
             "status": s.status, "submitted_at": s.submitted_at} for s in rows]


@app.post("/automate/refresh-now")
def refresh_now(db: Session = Depends(get_db)):
    from .scheduler import refresh_listings
    return refresh_listings(db)


@app.get("/compare")
def compare(variant_id: int, db: Session = Depends(get_db)):
    """Latest accepted/flagged reading per store for a variant.

    Stale after 12h (flagged in payload); readings older than 48h are hidden.
    """
    now = datetime.now(timezone.utc)
    rows = []
    listings = db.query(models.Listing).filter_by(variant_id=variant_id).all()
    for listing in listings:
        store = db.get(models.Store, listing.store_id)
        latest = (
            db.query(models.Reading)
            .filter_by(listing_id=listing.id)
            .order_by(models.Reading.observed_at.desc())
            .first()
        )
        observed = _as_utc(latest.observed_at) if latest else None
        if not latest or observed < now - timedelta(hours=48):
            continue
        rows.append({
            "store": store.name if store else None,
            "price": latest.price, "mrp": latest.mrp,
            "in_stock": latest.in_stock, "seller": latest.seller,
            "source": latest.source, "status": latest.status,
            "reason": latest.reason, "product_url": listing.product_url,
            "observed_at": observed,
            "stale": observed < now - timedelta(hours=12),
        })
    rows.sort(key=lambda r: (r["status"] != "accepted", r["price"] is None, r["price"] or 0))
    # One row per store: lowest valid (accepted) reading wins; marketplace
    # listings from the same store must not repeat the store in the table.
    by_store: dict = {}
    for r in rows:
        cur = by_store.get(r["store"])
        if cur is None or (cur["status"] != "accepted" and r["status"] == "accepted"):
            by_store[r["store"]] = r
    return sorted(by_store.values(),
                  key=lambda r: (r["status"] != "accepted", r["price"] is None, r["price"] or 0))
