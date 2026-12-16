from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...application.discovery_service import DiscoveryService
from ...domain.constants import StoreName
from ..dependencies import get_db, get_registry, require_admin
from ..schemas import DiscoverIn

# Discovery makes many outbound requests to stores: admin only.
router = APIRouter(tags=["discovery"], dependencies=[Depends(require_admin)])


@router.post("/discover/amazon")
def discover_amazon(
    payload: DiscoverIn, db: Session = Depends(get_db), registry=Depends(get_registry)
):
    return DiscoveryService(db, registry).discover(
        StoreName.AMAZON_IN, payload.query, payload.fetch_products
    )


@router.post("/discover/flipkart")
def discover_flipkart(
    payload: DiscoverIn, db: Session = Depends(get_db), registry=Depends(get_registry)
):
    return DiscoveryService(db, registry).discover(
        StoreName.FLIPKART, payload.query, payload.fetch_products
    )


@router.post("/discover/{store_name}")
def discover_store(
    store_name: str,
    payload: DiscoverIn,
    db: Session = Depends(get_db),
    registry=Depends(get_registry),
):
    """Generic discovery for any registered adapter (e.g. /discover/Apple India)."""
    if store_name not in registry:
        raise HTTPException(
            status_code=404, detail=f"no adapter registered for store: {store_name}"
        )
    return DiscoveryService(db, registry).discover(
        store_name, payload.query, payload.fetch_products
    )
