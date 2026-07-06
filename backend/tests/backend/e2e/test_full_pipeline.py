import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy import select

from app.models.entities import RawPost, Internship, Company, Recruiter, Notification, ProcessingStatus
from app.api.discovery import run_discovery
from app.api.parser import run_parser
from app.api.recruiter import run_recruiter_extraction
from app.api.ai import run_ai_enrichment
from app.api.notifications import run_notification_batch
from app.services.dashboard import dashboard_service

from tests.backend.fixtures.linkedin_posts import MOCK_POSTS

@pytest.mark.asyncio
async def test_full_internwatch_pipeline(db_session):
    # =========================================================
    # PHASE 1: DISCOVERY (Ingestion of Raw Posts)
    # =========================================================
    # We'll just write the raw posts directly to the DB to simulate discovery
    # since discovery relies on Playwright which we want to bypass entirely.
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
    
    # Verify Phase 1
    db_session.expunge_all()
    raw_posts = (await db_session.execute(select(RawPost))).scalars().all()
    assert len(raw_posts) == 3
    assert all(rp.processing_status == ProcessingStatus.PENDING for rp in raw_posts)

    # =========================================================
    # PHASE 2: PARSER PIPELINE (RawPost -> Internship)
    # =========================================================
    await run_parser()
    
    # Verify Phase 2
    db_session.expunge_all()
    parsed_internships = (await db_session.execute(select(Internship))).scalars().all()
    assert len(parsed_internships) == 1
    
    # Check if raw posts were marked PROCESSED or FAILED appropriately
    db_session.expunge_all()
    raw_posts = (await db_session.execute(select(RawPost))).scalars().all()
    print("RAW POSTS STATUSES:", [rp.processing_status for rp in raw_posts])
    processed_count = sum(1 for rp in raw_posts if rp.processing_status == ProcessingStatus.PROCESSED)
    failed_count = sum(1 for rp in raw_posts if rp.processing_status == ProcessingStatus.FAILED)
    assert processed_count == 1
    assert failed_count == 2
    
    # Check parsed content
    assert parsed_internships[0].recruiter_status == ProcessingStatus.PENDING
    assert parsed_internships[0].ai_status == ProcessingStatus.PENDING

    # =========================================================
    # PHASE 3: RECRUITER EXTRACTION
    # =========================================================
    await run_recruiter_extraction()
    
    # Verify Phase 3
    db_session.expunge_all()
    companies = (await db_session.execute(select(Company))).scalars().all()
    recruiters = (await db_session.execute(select(Recruiter))).scalars().all()
    
    # Extracted from standard post
    assert len(companies) >= 1
    assert len(recruiters) >= 1
    
    internships = (await db_session.execute(select(Internship))).scalars().all()
    assert all(i.recruiter_status == ProcessingStatus.PROCESSED for i in internships)

    # =========================================================
    # PHASE 4: AI ENRICHMENT
    # =========================================================
    from app.schemas.ai import AIEnrichmentOutput
    with patch("app.services.ai.providers.MistralProvider.enrich") as mock_enrich:
        # Mock Gemini response
        mock_output = AIEnrichmentOutput(
            opportunity_score=95, 
            confidence_score=90, 
            reasoning_summary="Great fit", 
            category="SWE",
            required_skills=["Python"],
            preferred_skills=["FastAPI"],
            technology_stack=["Python"],
            work_mode="Remote",
            experience_level="Student",
            short_summary="A summary"
        )
        mock_enrich.return_value = (mock_output, 100, 0.01)
        
        await run_ai_enrichment()
        
    # Verify Phase 4
    db_session.expunge_all()
    enriched = (await db_session.execute(select(Internship))).scalars().all()
    assert all(i.ai_status == ProcessingStatus.PROCESSED for i in enriched)
    assert enriched[0].opportunity_score == 95
    assert enriched[0].confidence_score == 90
    assert enriched[0].notification_status == ProcessingStatus.PENDING

    # =========================================================
    # PHASE 5: NOTIFICATION
    with patch("app.services.notifications.providers.SMTPProvider.send_email") as mock_send_email:
        mock_send_email.return_value = True
        await run_notification_batch()
        
        # Should send notifications for the high score items
        assert mock_send_email.call_count >= 1
        
    # Verify Phase 5
    db_session.expunge_all()
    notified = (await db_session.execute(select(Internship))).scalars().all()
    assert all(i.notification_status == ProcessingStatus.PROCESSED for i in notified)
    
    notifications = (await db_session.execute(select(Notification))).scalars().all()
    assert len(notifications) >= 1
    
    # Verify Idempotency (running again should not send emails)
    with patch("app.services.notifications.providers.SMTPProvider.send_email") as mock_send_email2:
        await run_notification_batch()
        assert mock_send_email2.call_count == 0 # No duplicates

    # =========================================================
    # PHASE 6: DASHBOARD API
    # =========================================================
    stats = await dashboard_service.get_home_stats()
    assert stats.total_internships == 1
    assert stats.avg_opportunity_score == 95.0
    
    items, total = await dashboard_service.get_internships()
    assert total == 1
    assert items[0].status == "NEW"
    
    print("Full E2E Pipeline verified successfully!")
