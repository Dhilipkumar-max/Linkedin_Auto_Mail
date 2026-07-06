import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy import select

from app.models.entities import Internship, RawPost, ProcessingStatus
from app.api.ai import run_ai_enrichment


@pytest.mark.asyncio
async def test_ai_recovery_pipeline(db_session):
    # Setup: Create an internship pending AI
    raw_post = RawPost(linkedin_post_url="https://example.com/recovery", raw_text="Text", discovery_method="tests")
    db_session.add(raw_post)
    await db_session.flush()
    
    internship = Internship(
        raw_post_id=raw_post.id,
        title="Test Intern",
        location="Remote",
        ai_status=ProcessingStatus.PENDING
    )
    db_session.add(internship)
    await db_session.commit()
    
    # 1. Simulate AI Failure
    with patch("app.services.ai.providers.MistralProvider.enrich") as mock_enrich:
        mock_enrich.side_effect = Exception("API Timeout")
        
        # Run pipeline - should catch exception and mark FAILED
        await run_ai_enrichment()
        
    failed_intern = (await db_session.execute(select(Internship).where(Internship.id == internship.id))).scalars().first()
    await db_session.refresh(failed_intern)
    assert failed_intern.ai_status == ProcessingStatus.FAILED
    
    # 2. Reset status to simulate a retry mechanism (or manually triggered retry)
    failed_intern.ai_status = ProcessingStatus.PENDING
    await db_session.commit()
    
    # 3. Simulate Successful Recovery
    from app.schemas.ai import AIEnrichmentOutput
    with patch("app.services.ai.providers.MistralProvider.enrich") as mock_enrich_success:
        mock_output = AIEnrichmentOutput(
            opportunity_score=85, 
            confidence_score=80, 
            reasoning_summary="Good", 
            category="Data",
            required_skills=["SQL"],
            preferred_skills=["Python"],
            technology_stack=["DB"],
            work_mode="Remote",
            experience_level="Student",
            short_summary="A summary"
        )
        mock_enrich_success.return_value = (mock_output, 100, 0.01)
        
        await run_ai_enrichment()
        
    recovered_intern = (await db_session.execute(select(Internship).where(Internship.id == internship.id))).scalars().first()
    await db_session.refresh(recovered_intern)
    assert recovered_intern.ai_status == ProcessingStatus.PROCESSED
    assert recovered_intern.opportunity_score == 85
