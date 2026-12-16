"""Public: ask for a phone that is not listed. Rate-limited per IP; after
REQUEST_THRESHOLD different people ask, the phone is added and searched."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ...application.product_discovery_service import discover_products
from ...application.request_service import RequestService, requester_id
from ...config import get_settings
from ...domain.constants import RequestStatus
from ..dependencies import get_db, get_registry, get_session_factory, require_admin
from ..ratelimit import client_ip, rate_limit
from ..schemas import ProductRequestIn

router = APIRouter(tags=["requests"])


@router.post("/requests", dependencies=[Depends(rate_limit("requests", 10, 3600))])
def request_phone(
    payload: ProductRequestIn,
    request: Request,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    registry=Depends(get_registry),
    session_factory=Depends(get_session_factory),
):
    settings = get_settings()
    svc = RequestService(
        db, threshold=settings.request_threshold, window_days=settings.request_window_days
    )
    try:
        result = svc.submit(payload.query, requester_id(client_ip(request), settings.request_salt))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    if result["status"] == RequestStatus.ADDED:
        background.add_task(
            discover_products,
            session_factory,
            registry,
            product_ids=[result["product_id"]],
            skip_browser=settings.discovery_skip_browser,
            max_products=settings.discovery_max_products,
        )
    return result


@router.get("/admin/requests", dependencies=[Depends(require_admin)], tags=["admin"])
def list_requests(db: Session = Depends(get_db)):
    settings = get_settings()
    return RequestService(
        db, threshold=settings.request_threshold, window_days=settings.request_window_days
    ).summary()
