from fastapi import APIRouter, HTTPException, status

from app.schemas.ai import AIHealth, AIMetrics, AIRunResponse
from app.services.ai.metrics import ai_metrics
from app.services.ai.pipeline import AIEnrichmentService

router = APIRouter()
pipeline_service = AIEnrichmentService()


@router.post("/run", response_model=AIRunResponse, status_code=status.HTTP_202_ACCEPTED)
async def run_ai_enrichment():
    try:
        processed_count = await pipeline_service.process_batch()
        return AIRunResponse(
            message="AI enrichment batch executed successfully.",
            batch_size=processed_count,
            processed_count=processed_count,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics", response_model=AIMetrics)
async def get_ai_metrics():
    queue_size = await pipeline_service.get_queue_size()
    return ai_metrics.get_metrics(queue_size)


@router.get("/status", response_model=AIHealth)
async def get_ai_status():
    return ai_metrics.get_health()
