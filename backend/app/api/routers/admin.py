"""Admin API: add catalogue products and confirm which store listings are the
right product. Every route needs the X-Admin-Key header (see require_admin).

Adding a product queues a background search of every store on this instance
(skipping browser-based adapters if DISCOVERY_SKIP_BROWSER=1); the scheduled
discovery job keeps searching all products afterwards.
"""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from ...application.catalogue_service import add_product
from ...application.product_discovery_service import ProductDiscoveryService, discover_products
from ...config import get_settings
from ...domain.constants import DiscoveryState, HealthStatus, ListingMatch
from ...infrastructure.models import utcnow
from ...infrastructure.repositories import (
    ListingRepository,
    ProductRepository,
    ReadingRepository,
    StoreRepository,
)
from ..dependencies import get_db, get_registry, get_session_factory, require_admin
from ..schemas import ProductIn

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _product_dict(p, listings) -> dict:
    counts = {"live": 0, ListingMatch.PENDING_REVIEW: 0, ListingMatch.REJECTED: 0}
    for item in listings:
        if item.match_status in (ListingMatch.PENDING_REVIEW, ListingMatch.REJECTED):
            counts[item.match_status] += 1
        else:
            counts["live"] += 1
    return {
        "id": p.id,
        "brand": p.brand,
        "model": p.model,
        "category": p.category,
        "source": p.source,
        "discovery_state": p.discovery_state,
        "discovery_note": p.discovery_note,
        "discovery_updated_at": p.discovery_updated_at,
        "variants": [
            {"id": v.id, "storage_gb": v.storage_gb, "ram_gb": v.ram_gb}
            for v in sorted(p.variants, key=lambda v: (v.storage_gb, v.ram_gb or 0))
        ],
        "listings": counts,
    }


def _listing_dict(item, stores, readings) -> dict:
    store = stores.by_id(item.store_id)
    variant = item.variant
    latest = readings.latest(item.id)
    return {
        "id": item.id,
        "store": store.name if store else None,
        "store_website": store.website if store else None,
        "variant_id": item.variant_id,
        "brand": variant.product.brand if variant else None,
        "model": variant.product.model if variant else None,
        "storage_gb": variant.storage_gb if variant else None,
        "ram_gb": variant.ram_gb if variant else None,
        "title": item.title,
        "product_url": item.product_url,
        "colour": item.colour,
        "match_status": item.match_status,
        "match_score": item.match_score,
        "match_reasons": item.match_reasons,
        "price": latest.price if latest else None,
        "reading_status": latest.status if latest else None,
        "observed_at": latest.observed_at if latest else None,
    }


def _queue_discovery(background: BackgroundTasks, session_factory, registry, product_id):
    settings = get_settings()
    background.add_task(
        discover_products,
        session_factory,
        registry,
        product_ids=[product_id],
        skip_browser=settings.discovery_skip_browser,
        max_products=settings.discovery_max_products,
    )


@router.get("/check")
def check():
    """Lets the UI verify a key before showing admin tools."""
    return {HealthStatus.OK: True}


@router.get("/products")
def list_products(db: Session = Depends(get_db)):
    listings = ListingRepository(db)
    return [_product_dict(p, listings.for_product(p.id)) for p in ProductRepository(db).all()]


@router.post("/products", status_code=201)
def create_product(
    payload: ProductIn,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    registry=Depends(get_registry),
    session_factory=Depends(get_session_factory),
):
    try:
        product, new_variants, created = add_product(
            db,
            brand=payload.brand,
            model=payload.model,
            storages_gb=payload.storages_gb,
            ram_gb=payload.ram_gb,
            variants=[(v.storage_gb, v.ram_gb) for v in payload.variants],
            category=payload.category,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    _queue_discovery(background, session_factory, registry, product.id)
    body = _product_dict(product, ListingRepository(db).for_product(product.id))
    body["created"] = created
    body["new_variant_ids"] = [v.id for v in new_variants]
    return body


@router.post("/products/{product_id}/discover", status_code=202)
def rediscover(
    product_id: int,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    registry=Depends(get_registry),
    session_factory=Depends(get_session_factory),
):
    product = ProductRepository(db).by_id(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="unknown product")
    if ProductDiscoveryService(db, registry).is_running(product):
        raise HTTPException(status_code=409, detail="a search is already running")
    product.discovery_state = DiscoveryState.QUEUED
    product.discovery_note = "waiting to search stores"
    product.discovery_updated_at = utcnow()
    db.commit()
    _queue_discovery(background, session_factory, registry, product.id)
    return {"id": product.id, "discovery_state": product.discovery_state}


@router.get("/review")
def review_queue(db: Session = Depends(get_db)):
    stores, readings = StoreRepository(db), ReadingRepository(db)
    return [_listing_dict(i, stores, readings) for i in ListingRepository(db).pending_review()]


@router.get("/products/{product_id}/listings")
def product_listings(product_id: int, db: Session = Depends(get_db)):
    """Every listing found for a product (live, pending, rejected) so a wrong
    auto-approved one can be rejected too."""
    stores, readings = StoreRepository(db), ReadingRepository(db)
    return [
        _listing_dict(i, stores, readings) for i in ListingRepository(db).for_product(product_id)
    ]


def _decide(db, listing_id: int, status: str, note: str) -> dict:
    listings = ListingRepository(db)
    listing = listings.by_id(listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="unknown listing")
    reasons = f"{note}; {listing.match_reasons}" if listing.match_reasons else note
    listings.set_match(listing, status, reasons=reasons)
    return {"id": listing.id, "match_status": listing.match_status}


@router.post("/listings/{listing_id}/approve")
def approve(listing_id: int, db: Session = Depends(get_db)):
    return _decide(db, listing_id, ListingMatch.APPROVED, "approved by admin")


@router.post("/listings/{listing_id}/reject")
def reject(listing_id: int, db: Session = Depends(get_db)):
    return _decide(db, listing_id, ListingMatch.REJECTED, "rejected by admin")
