import asyncio
from app.db.session import AsyncSessionLocal
from app.models.entities import RawPost
from app.models.settings import SystemSetting
from sqlalchemy import delete
from app.services.parser.pipeline import ParserPipelineService
from app.services.ai.pipeline import AIEnrichmentService
from app.services.notifications.pipeline import NotificationPipelineService
from app.services.settings import SystemSettingsService, config_cache
import uuid

async def trigger():
    print("Fixing Settings...")
    async with AsyncSessionLocal() as db:
        await db.execute(delete(SystemSetting).where(SystemSetting.key == "ai.provider"))
        await db.commit()
        await SystemSettingsService.reset_to_defaults(db)
        await config_cache.reload(db)
        
    print("Injecting Mock Post...")
    async with AsyncSessionLocal() as db:
        unique_id = uuid.uuid4()
        post = RawPost(
            source_platform="LinkedIn",
            linkedin_post_url=f"https://www.linkedin.com/posts/mock_{unique_id}",
            post_author_name="Jane Doe",
            author_profile_url="https://www.linkedin.com/in/janedoe",
            company_name="Google",
            raw_text=f"Google is hiring! We are looking for a Software Engineering Intern for Summer 2026! Requirements: React, Python, Machine Learning. High stipend! Location: Remote. Apply now: https://careers.google.com/intern/{unique_id}",
            processing_status="PENDING",
            discovery_method="tests",
            posted_time_text="Just now"
        )
        db.add(post)
        await db.commit()

    print("Running Parser...")
    parser = ParserPipelineService()
    await parser.process_batch()
    
    print("Running AI Enrichment...")
    ai = AIEnrichmentService()
    await ai.process_batch()
    
    print("Running Notification Engine...")
    notif = NotificationPipelineService()
    await notif.process_batch()
    
    print("Done! You should have received an application email.")

if __name__ == "__main__":
    asyncio.run(trigger())
