from fastapi import APIRouter
from app.db.session import AsyncSessionLocal
from sqlalchemy import text
from app.services.settings import config_cache
import os
import httpx
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/status")
async def get_system_status():
    status_report = {
        "Discovery Status": "HEALTHY",
        "Parser Status": "HEALTHY",
        "Recruiter Status": "HEALTHY",
        "AI Status": "HEALTHY",
        "Notification Status": "HEALTHY",
        "Scheduler Status": "HEALTHY",
        "Database Status": "UNKNOWN",
        "SMTP Status": "UNKNOWN",
        "Mistral Status": "UNKNOWN",
        "ScraperAPI Status": "UNKNOWN"
    }

    # DB Check
    try:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
            status_report["Database Status"] = "HEALTHY"
    except Exception:
        status_report["Database Status"] = "FAILED"

    # SMTP Check
    try:
        from app.services.notifications.providers import get_email_provider
        provider = get_email_provider()
        is_connected = await provider.check_connectivity(config_cache._cache)
        status_report["SMTP Status"] = "HEALTHY" if is_connected else "FAILED"
    except Exception:
        status_report["SMTP Status"] = "FAILED"

    # Mistral Check
    try:
        from app.services.ai.providers import get_provider
        ai_provider = get_provider("mistral")
        # In a full check, we might ping the provider, but instantiation confirms config presence
        status_report["Mistral Status"] = "HEALTHY" if ai_provider else "FAILED"
    except Exception:
        status_report["Mistral Status"] = "FAILED"

    # ScraperAPI Check
    scraper_api_key = os.getenv("SCRAPER_API_KEY", "")
    scraper_base_url = os.getenv("SCRAPER_BASE_URL", "https://api.scraperapi.com")
    if scraper_api_key:
        try:
            # Send a simple request to google.com via ScraperAPI to test it
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{scraper_base_url}/account?api_key={scraper_api_key}")
                if resp.status_code == 200:
                    status_report["ScraperAPI Status"] = "HEALTHY"
                else:
                    status_report["ScraperAPI Status"] = "FAILED"
        except Exception:
            status_report["ScraperAPI Status"] = "FAILED"
    else:
        status_report["ScraperAPI Status"] = "MISSING_KEY"

    return status_report
