import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.discovery import router as discovery_router
from app.api.linkedin import router as linkedin_router
from app.api.parser import router as parser_router
from app.api.recruiter import router as recruiter_router
from app.api.ai import router as ai_router
from app.api.notifications import router as notifications_router
from app.api.dashboard import router as dashboard_router
from app.api.scheduler import router as scheduler_router
from app.api.settings import router as settings_router
from app.api.users import router as users_router
from app.api.test import router as test_router
from app.api.system import router as system_router
from app.core.config import get_settings
from app.core.constants import API_PREFIX, PROJECT_NAME
from app.core.logger import setup_logger
from app.health.router import router as health_router
from app.services.scheduler import scheduler_manager

setup_logger()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title=PROJECT_NAME,
    version=settings.app_version,
    description="Backend API for internwatch-ai",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=API_PREFIX, tags=["Health"])
app.include_router(users_router, prefix=f"{API_PREFIX}/users", tags=["Users"])
app.include_router(settings_router, prefix=f"{API_PREFIX}/settings", tags=["Settings"])
app.include_router(
    scheduler_router, prefix=f"{API_PREFIX}/scheduler", tags=["Scheduler"]
)
app.include_router(
    linkedin_router, prefix=f"{API_PREFIX}/linkedin", tags=["Linkedin"]
)
app.include_router(
    discovery_router, prefix=f"{API_PREFIX}/discovery", tags=["Discovery"]
)
app.include_router(
    parser_router, prefix=f"{API_PREFIX}/parser", tags=["Parser"]
)
app.include_router(
    recruiter_router, prefix=f"{API_PREFIX}/recruiters", tags=["Recruiter"]
)
app.include_router(
    ai_router, prefix=f"{API_PREFIX}/ai", tags=["AI"]
)
app.include_router(
    notifications_router, prefix=f"{API_PREFIX}/notifications", tags=["Notifications"]
)
app.include_router(
    dashboard_router, prefix=f"{API_PREFIX}/dashboard", tags=["Dashboard"]
)
app.include_router(
    test_router, prefix=f"{API_PREFIX}/test", tags=["Test"]
)
app.include_router(
    system_router, prefix=f"{API_PREFIX}/system", tags=["System"]
)


@app.on_event("startup")
async def startup_event() -> None:
    logger.info("Application starting up", extra={"environment": settings.environment})
    await scheduler_manager.register_jobs()
    scheduler_manager.start()


@app.on_event("shutdown")
async def shutdown_event() -> None:
    logger.info("Application shutting down")
    scheduler_manager.stop()
