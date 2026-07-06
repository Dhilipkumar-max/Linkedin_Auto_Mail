from fastapi import APIRouter, HTTPException, status

from app.schemas.recruiter import (
    RecruiterHealth,
    RecruiterMetrics,
    RecruiterRunResponse,
)
from app.services.recruiter.metrics import recruiter_metrics
from app.services.recruiter.pipeline import RecruiterPipelineService

router = APIRouter()
pipeline_service = RecruiterPipelineService()


@router.post(
    "/extract",
    response_model=RecruiterRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def run_recruiter_extraction():
    try:
        processed_count = await pipeline_service.process_batch()
        return RecruiterRunResponse(
            message="Recruiter extraction batch executed successfully.",
            batch_size=processed_count,
            processed_count=processed_count,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics", response_model=RecruiterMetrics)
async def get_recruiter_metrics():
    queue_size = await pipeline_service.get_queue_size()
    return recruiter_metrics.get_metrics(queue_size)


@router.get("/status", response_model=RecruiterHealth)
async def get_recruiter_status():
    return recruiter_metrics.get_health()
