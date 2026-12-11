from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...application.discovery_service import DiscoveryService
from ...domain.constants import StoreName
from ..dependencies import get_db, get_registry
from ..schemas import DiscoverIn

router = APIRouter(tags=["discovery"])


@router.post("/discover/amazon")
def discover_amazon(payload: DiscoverIn, db: Session = Depends(get_db),
                    registry=Depends(get_registry)):
    return DiscoveryService(db, registry).discover(StoreName.AMAZON_IN, payload.query,
                                                     payload.fetch_products)


@router.post("/discover/flipkart")
def discover_flipkart(payload: DiscoverIn, db: Session = Depends(get_db),
                      registry=Depends(get_registry)):
    return DiscoveryService(db, registry).discover(StoreName.FLIPKART, payload.query,
                                                    payload.fetch_products)
