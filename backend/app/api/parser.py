from fastapi import APIRouter, HTTPException, status

from app.schemas.parser import ParserHealth, ParserMetrics, ParserRunResponse
from app.services.parser.metrics import metrics_store
from app.services.parser.pipeline import ParserPipelineService

router = APIRouter()
pipeline_service = ParserPipelineService()


@router.post(
    "/run", response_model=ParserRunResponse, status_code=status.HTTP_202_ACCEPTED
)
async def run_parser():
    try:
        processed_count = await pipeline_service.process_batch()
        return ParserRunResponse(
            message="Parser batch executed successfully.",
            batch_size=processed_count,
            processed_count=processed_count,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics", response_model=ParserMetrics)
async def get_parser_metrics():
    queue_size = await pipeline_service.get_queue_size()
    return metrics_store.get_metrics(queue_size)


@router.get("/status", response_model=ParserHealth)
async def get_parser_status():
    return metrics_store.get_health()
