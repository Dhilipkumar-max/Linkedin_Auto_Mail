import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.services.scheduler import scheduler_manager

logger = logging.getLogger(__name__)
router = APIRouter()
START_TIME = time.time()


@router.get("/health")
async def health_check(
    settings: Settings = Depends(get_settings),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    uptime_seconds = int(time.time() - START_TIME)
    health_status = {
        "status": "healthy",
        "version": settings.app_version,
        "uptime": f"{uptime_seconds}s",
        "database": "unknown",
        "configuration": "loaded",
        "environment": settings.environment,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "scheduler": scheduler_manager.get_status().model_dump(),
    }
    try:
        await db.execute(text("SELECT 1"))
        health_status["database"] = "connected"
    except Exception as e:
        logger.error("Health check database failure", extra={"error": str(e)})
        health_status["database"] = "disconnected"
        health_status["status"] = "degraded"
    return health_status
