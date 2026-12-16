from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...application.price_service import PriceService
from ...domain.extraction import Extraction
from ..dependencies import get_db, require_admin
from ..schemas import ReadingIn

router = APIRouter(tags=["prices"])


@router.post("/readings", dependencies=[Depends(require_admin)])
def create_reading(payload: ReadingIn, db: Session = Depends(get_db)):
    extraction = Extraction(
        title=payload.title,
        price=payload.price,
        mrp=payload.mrp,
        in_stock=payload.in_stock,
        seller=payload.seller,
        condition=payload.condition,
        source=payload.source,
        product_url=payload.product_url,
        external_product_id=payload.external_product_id,
    )
    try:
        # Readings posted here come from an open product page (browser
        # extension / manual check), i.e. the product page itself.
        reading = PriceService(db).record_extraction(extraction, payload.store, page_confirmed=True)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {
        "id": reading.id,
        "status": reading.status,
        "reason": reading.reason,
        "price": reading.price,
    }


@router.get("/compare")
def compare(variant_id: int, colour: str | None = None, db: Session = Depends(get_db)):
    """Latest valid reading per store (stale>12h flagged, >48h hidden)."""
    return PriceService(db).get_compare(variant_id, colour=colour)


@router.get("/compare/coverage")
def compare_coverage(variant_id: int, db: Session = Depends(get_db)):
    """Stores with no price row for this variant, and why (not found, blocked,
    in review, not supported…)."""
    return PriceService(db).get_coverage(variant_id)


@router.get("/compare/colours")
def compare_colours(variant_id: int, db: Session = Depends(get_db)):
    """Colours observed for this variant (for the colour selector)."""
    return PriceService(db).get_colours(variant_id)


@router.get("/history")
def history(
    variant_id: int, colour: str | None = None, days: int = 90, db: Session = Depends(get_db)
):
    """Price history series per listing (oldest point first)."""
    return PriceService(db).get_history(variant_id, colour=colour, days=days)
