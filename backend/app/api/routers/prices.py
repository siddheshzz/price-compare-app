from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...application.price_service import PriceService
from ...domain.extraction import Extraction
from ..dependencies import get_db
from ..schemas import ReadingIn

router = APIRouter(tags=["prices"])


@router.post("/readings")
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
        reading = PriceService(db).record_extraction(extraction, payload.store)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {
        "id": reading.id,
        "status": reading.status,
        "reason": reading.reason,
        "price": reading.price,
    }


@router.get("/compare")
def compare(variant_id: int, db: Session = Depends(get_db)):
    """Latest valid reading per store (stale>12h flagged, >48h hidden)."""
    return PriceService(db).get_compare(variant_id)
