import pytest
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import Company, RawPost, ProcessingStatus

@pytest.mark.asyncio
async def test_create_company(db_session: AsyncSession):
    company = Company(name="Test Corp", linkedin_url="test.com", reputation_tier=1)
    db_session.add(company)
    await db_session.commit()
    await db_session.refresh(company)
    
    assert company.id is not None
    assert isinstance(company.id, UUID)
    assert company.name == "Test Corp"
    assert company.created_at is not None
    assert company.deleted_at is None

@pytest.mark.asyncio
async def test_raw_post_default_status(db_session: AsyncSession):
    post = RawPost(linkedin_post_id="123", post_text="Hiring", raw_html="<b>Hiring</b>")
    db_session.add(post)
    await db_session.commit()
    await db_session.refresh(post)
    
    assert post.processing_status == ProcessingStatus.PENDING
