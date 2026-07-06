from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.entities import ProcessingStatus
from app.services.recruiter.engine import DeterministicRecruiterExtractor
from app.services.recruiter.pipeline import RecruiterPipelineService


@pytest.fixture
def recruiter_engine():
    return DeterministicRecruiterExtractor()


@pytest.fixture
def pipeline_service():
    return RecruiterPipelineService()


def test_extract_public_identifier(recruiter_engine):
    url = "https://www.linkedin.com/in/jane-doe-12345/"
    assert recruiter_engine.extract_public_identifier(url) == "jane-doe-12345"
    assert recruiter_engine.extract_public_identifier(None) is None


def test_extract_member_id(recruiter_engine):
    html = '<html><div data-urn="urn:li:member:987654321">...</div></html>'
    assert recruiter_engine.extract_member_id(html) == "987654321"


def test_extract_job_title_from_headline(recruiter_engine):
    headline = "Senior Recruiter at Tech Corp | Hiring Engineers"
    assert (
        recruiter_engine.extract_job_title_from_headline(headline) == "Senior Recruiter"
    )


@pytest.mark.asyncio
@patch("app.services.recruiter.pipeline.AsyncSessionLocal")
@patch("app.services.recruiter.pipeline.config_cache")
async def test_process_batch_success(mock_cache, mock_db, pipeline_service):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance
    mock_cache.get.return_value = 10

    # Mock RawPost and Internship
    mock_raw_post = MagicMock()
    mock_raw_post.post_author_name = "Jane Doe"
    mock_raw_post.author_profile_url = "https://linkedin.com/in/jane"
    mock_raw_post.raw_html = "urn:li:member:123"

    mock_intern = MagicMock()
    mock_intern.id = "intern-1"
    mock_intern.company_id = "comp-1"
    mock_intern.raw_post = mock_raw_post

    mock_posts_result = MagicMock()
    mock_posts_result.scalars.return_value.all.return_value = [mock_intern]

    mock_dup_result = MagicMock()
    mock_dup_result.scalars.return_value.first.return_value = None

    mock_db_instance.execute = AsyncMock(
        side_effect=[
            mock_posts_result,  # fetch pending
            mock_dup_result,  # duplicate check
        ]
    )

    count = await pipeline_service.process_batch()

    assert count == 1
    assert mock_intern.recruiter_status == ProcessingStatus.PROCESSED
    mock_db_instance.add.assert_called_once()  # Adds new Recruiter


@pytest.mark.asyncio
@patch("app.services.recruiter.pipeline.AsyncSessionLocal")
@patch("app.services.recruiter.pipeline.config_cache")
async def test_process_batch_validation_error(mock_cache, mock_db, pipeline_service):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance
    mock_cache.get.return_value = 10

    mock_raw_post = MagicMock()
    mock_raw_post.post_author_name = None  # Missing name -> validation error

    mock_intern = MagicMock()
    mock_intern.raw_post = mock_raw_post

    mock_posts_result = MagicMock()
    mock_posts_result.scalars.return_value.all.return_value = [mock_intern]
    mock_db_instance.execute = AsyncMock(return_value=mock_posts_result)

    await pipeline_service.process_batch()

    assert mock_intern.recruiter_status == ProcessingStatus.FAILED
    mock_db_instance.add.assert_called_once()  # Logs error
