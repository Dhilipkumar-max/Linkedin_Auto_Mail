from typing import List

from fastapi import APIRouter, HTTPException, status

from app.schemas.notification import (
    NotificationHealth,
    NotificationLogResponse,
    NotificationMetrics,
    NotificationRunResponse,
)
from app.services.notifications.metrics import notification_metrics
from app.services.notifications.pipeline import NotificationPipelineService

router = APIRouter()
pipeline_service = NotificationPipelineService()


@router.post(
    "/run", response_model=NotificationRunResponse, status_code=status.HTTP_202_ACCEPTED
)
async def run_notification_batch():
    try:
        processed_count, sent_count = await pipeline_service.process_batch()
        return NotificationRunResponse(
            message="Notification batch executed successfully.",
            processed_count=processed_count,
            sent_count=sent_count,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/resend/{internship_id}", status_code=status.HTTP_200_OK)
async def resend_notification(internship_id: str):
    try:
        await pipeline_service.resend_notification(internship_id)
        return {"message": f"Internship {internship_id} re-queued for notification."}
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics", response_model=NotificationMetrics)
async def get_notification_metrics():
    queue_size = await pipeline_service.get_queue_size()
    return notification_metrics.get_metrics(queue_size)


@router.get("/status", response_model=NotificationHealth)
async def get_notification_status():
    return await notification_metrics.get_health()


@router.get("/history", response_model=List[NotificationLogResponse])
async def get_notification_history(limit: int = 50):
    logs = await pipeline_service.get_history(limit)
    return [
        NotificationLogResponse(
            id=log.id,
            recipient=log.recipient,
            subject=log.subject,
            delivery_status=log.delivery_status,
            error_message=log.error_message,
            created_at=log.created_at,
        )
        for log in logs
    ]
