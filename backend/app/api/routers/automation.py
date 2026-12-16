from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...application.refresh_service import RefreshService
from ..dependencies import get_db, get_registry, require_admin

# A full refresh fetches every listing: admin only.
router = APIRouter(tags=["automation"], dependencies=[Depends(require_admin)])


@router.post("/automate/refresh-now")
def refresh_now(
    max_listings: int | None = None, db: Session = Depends(get_db), registry=Depends(get_registry)
):
    """Manual one-off refresh (the periodic worker does this on a timer)."""
    return RefreshService(db, registry).refresh_listings(max_listings)
