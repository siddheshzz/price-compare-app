from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...application.community_service import CommunityService
from ..dependencies import get_db
from ..ratelimit import rate_limit
from ..schemas import CommunityIn

router = APIRouter(tags=["community"])


@router.post(
    "/community/submissions", dependencies=[Depends(rate_limit("community-submissions", 20, 3600))]
)
def create_community_submission(payload: CommunityIn, db: Session = Depends(get_db)):
    try:
        s = CommunityService(db).submit(
            variant_id=payload.variant_id,
            store_id=payload.store_id,
            price=payload.price,
            contributor=payload.contributor,
            product_url=payload.product_url,
            seller=payload.seller,
            in_stock=payload.in_stock,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {"id": s.id, "status": s.status, "reason": getattr(s, "_reason", None)}


@router.get("/community/consensus")
def community_consensus(
    variant_id: int, store_id: int | None = None, db: Session = Depends(get_db)
):
    return CommunityService(db).consensus_for(variant_id, store_id)


@router.get("/community/submissions")
def community_submissions(variant_id: int, db: Session = Depends(get_db)):
    return [
        {
            "id": s.id,
            "store_id": s.store_id,
            "price": s.price,
            "contributor": s.contributor,
            "seller": s.seller,
            "product_url": s.product_url,
            "in_stock": s.in_stock,
            "status": s.status,
            "submitted_at": s.submitted_at,
        }
        for s in CommunityService(db).list_submissions(variant_id)
    ]
