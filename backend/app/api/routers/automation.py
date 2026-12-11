from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...application.refresh_service import RefreshService
from ..dependencies import get_db, get_registry

router = APIRouter(tags=["automation"])


@router.post("/automate/refresh-now")
def refresh_now(db: Session = Depends(get_db), registry=Depends(get_registry)):
    return RefreshService(db, registry).refresh_listings()
