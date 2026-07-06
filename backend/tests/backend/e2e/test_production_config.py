import pytest
import os
import asyncio
from sqlalchemy import select

from app.models.entities import RawPost, Internship, Company, Recruiter, Notification, ProcessingStatus, EmailLog
from app.models.settings import SystemSetting, SettingCategory
from app.api.parser import run_parser
from app.api.recruiter import run_recruiter_extraction
from app.api.ai import run_ai_enrichment
from app.api.notifications import run_notification_batch
from app.services.dashboard import dashboard_service
from app.services.settings import config_cache

from tests.backend.fixtures.linkedin_posts import MOCK_POSTS

@pytest.mark.asyncio
async def test_production_config_pipeline(db_session):
    import logging
    logger = logging.getLogger("test_production")
    
    # Configure production settings for this test
    
    settings_updates = [
        SystemSetting(key="ai.provider", value="mistral", category=SettingCategory.AI, description="AI Provider", default_value="gemini"),
        SystemSetting(key="notification.recipients", value="dhilipkumar.240086@cse.ritchennai.edu.in", category=SettingCategory.NOTIFICATIONS, description="Recipients", default_value=""),
        SystemSetting(key="notification.enabled", value="true", category=SettingCategory.NOTIFICATIONS, description="Enabled", default_value="true"),
        SystemSetting(key="notification.opportunity_threshold", value="75", category=SettingCategory.NOTIFICATIONS, description="Threshold", default_value="75"),
    ]
    
    for setting in settings_updates:
        # Upsert logic
        existing = (await db_session.execute(select(SystemSetting).where(SystemSetting.key == setting.key))).scalar_one_or_none()
        if existing:
            existing.value = setting.value
        else:
            db_session.add(setting)
    
    await db_session.commit()
    await config_cache.reload(db_session)
    
    logger.info("Discovery Started")
    # Simulate Discovery saving RawPosts (Phase 1)
    for post_data in MOCK_POSTS:
        raw_post = RawPost(
            linkedin_post_url=post_data["linkedin_post_url"],
            post_author_name=post_data["post_author_name"],
            author_profile_url=post_data["author_profile_url"],
            company_name=post_data["company_name"],
            raw_text=post_data["raw_text"],
            posted_time_text=post_data["posted_time_text"],
            discovery_method="tests",
            processing_status=ProcessingStatus.PENDING
        )
        db_session.add(raw_post)
    await db_session.commit()
    logger.info("Discovery Finished. RawPosts inserted.")
    
    # PHASE 2: Parser
    logger.info("Parser Started")
    await run_parser()
    logger.info("Parser Finished")
    
    db_session.expunge_all()
    internships = (await db_session.execute(select(Internship))).scalars().all()
    assert len(internships) >= 1
    
    # PHASE 3: Recruiter
    logger.info("Recruiter Started")
    await run_recruiter_extraction()
    logger.info("Recruiter Finished")
    
    db_session.expunge_all()
    recruiters = (await db_session.execute(select(Recruiter))).scalars().all()
    assert len(recruiters) >= 1
    
    # PHASE 4: AI Enrichment
    logger.info("AI Started")
    await run_ai_enrichment()
    logger.info("AI Finished")
    
    db_session.expunge_all()
    enriched = (await db_session.execute(select(Internship))).scalars().all()
    assert all(i.ai_status == ProcessingStatus.PROCESSED for i in enriched)
    assert enriched[0].opportunity_score > 0
    assert enriched[0].confidence_score > 0
    
    # PHASE 5: Notification
    logger.info("Notification Started")
    await run_notification_batch()
    logger.info("Notification Finished")
    
    db_session.expunge_all()
    notifications = (await db_session.execute(select(Notification))).scalars().all()
    assert len(notifications) >= 1
    
    # Wait for background email task
    await asyncio.sleep(1)
    
    db_session.expunge_all()
    email_logs = (await db_session.execute(select(EmailLog))).scalars().all()
    # At least one log should indicate SUCCESS (or it uses mock so it creates SUCCESS)
    assert len(email_logs) >= 1
    assert email_logs[0].delivery_status == "SUCCESS"
    logger.info("Email Sent Successfully")
    
    # PHASE 6: Dashboard Verification
    stats = await dashboard_service.get_home_stats()
    assert stats.total_internships >= 1
    
    logger.info("Production Pipeline Verification Complete")
