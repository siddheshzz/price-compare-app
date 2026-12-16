from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...infrastructure.repositories import ProductRepository, StoreRepository
from ..dependencies import get_db

router = APIRouter(tags=["catalogue"])


@router.get("/catalogue")
def catalogue(db: Session = Depends(get_db)):
    return [
        {
            "id": p.id,
            "brand": p.brand,
            "model": p.model,
            "category": p.category,
            "discovery_state": p.discovery_state,
            "discovery_note": p.discovery_note,
            "variants": [
                {"id": v.id, "ram_gb": v.ram_gb, "storage_gb": v.storage_gb, "colour": v.colour}
                for v in p.variants
            ],
        }
        for p in ProductRepository(db).all()
    ]


@router.get("/stores")
def stores(db: Session = Depends(get_db)):
    return [
        {
            "id": s.id,
            "name": s.name,
            "acquisition_method": s.acquisition_method,
            "automation_works": s.automation_works,
            "last_success_at": s.last_success_at,
            "last_error": s.last_error,
            "website": s.website,
        }
        for s in StoreRepository(db).all()
    ]
