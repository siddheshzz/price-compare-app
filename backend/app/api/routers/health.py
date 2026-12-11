from fastapi import APIRouter

from ...domain.constants import HealthStatus

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    return {HealthStatus.OK: True}
