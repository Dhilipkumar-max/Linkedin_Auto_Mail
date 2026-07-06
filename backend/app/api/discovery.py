from fastapi import APIRouter, HTTPException, status

from app.schemas.discovery import (
    DiscoveryHealth,
    DiscoveryMetrics,
    DiscoveryRunResponse,
)
from app.services.linkedin.discovery import OpportunityDiscoveryService

router = APIRouter()
discovery_service = OpportunityDiscoveryService()


@router.get("/metrics", response_model=DiscoveryMetrics)
async def get_discovery_metrics():
    metrics = await discovery_service.get_metrics()
    return metrics


@router.get("/health", response_model=DiscoveryHealth)
async def get_discovery_health():
    health = await discovery_service.get_health()
    return health


@router.post(
    "/run", response_model=DiscoveryRunResponse, status_code=status.HTTP_202_ACCEPTED
)
async def run_discovery():
    try:
        run_id = await discovery_service.run_discovery()
        return DiscoveryRunResponse(
            message="Opportunity discovery workflow started.", run_id=run_id
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
