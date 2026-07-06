from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.entities import ProcessingStatus
from app.services.parser.engine import DeterministicParser
from app.services.parser.pipeline import ParserPipelineService


@pytest.fixture
def parser_engine():
    return DeterministicParser()


@pytest.fixture
def pipeline_service():
    return ParserPipelineService()


def test_engine_normalize(parser_engine):
    text = "This   is \u200ba \xa0 test"
    assert parser_engine.normalize_text(text) == "This is a test"


def test_engine_extract_url(parser_engine):
    text = "Apply here: https://example.com/apply or https://linkedin.com/jobs"
    assert parser_engine.extract_url(text) == "https://example.com/apply"


def test_engine_extract_company(parser_engine):
    text = "Looking for an intern at Google for the summer."
    assert parser_engine.extract_company(text) == "Google"


def test_engine_extract_title(parser_engine):
    text = "We are looking for a Data Science Intern to join us."
    assert parser_engine.extract_title(text) == "A Data Science Intern"


def test_engine_extract_location(parser_engine):
    assert parser_engine.extract_location("This is a remote position") == "Remote"
    assert (
        parser_engine.extract_location("Office in Seattle, WA is open") == "Seattle, WA"
    )


@pytest.mark.asyncio
@patch("app.services.parser.pipeline.AsyncSessionLocal")
@patch("app.services.parser.pipeline.config_cache")
async def test_process_batch_success(mock_cache, mock_db, pipeline_service):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    mock_cache.get.return_value = 10

    # Mock RawPost
    mock_post = MagicMock()
    mock_post.id = "post-1"
    mock_post.raw_text = (
        "Software Engineering Intern at Microsoft. Apply https://microsoft.com/jobs"
    )
    mock_post.company_name = None
    mock_post.post_author_name = "Jane Doe"
    mock_post.author_profile_url = "https://linkedin.com/in/jane"

    # Mock the queries
    mock_posts_result = MagicMock()
    mock_posts_result.scalars.return_value.all.return_value = [mock_post]

    mock_dup_result = MagicMock()
    mock_dup_result.scalars.return_value.first.return_value = None

    mock_comp_result = MagicMock()
    mock_comp_result.scalars.return_value.first.return_value = None

    mock_rec_result = MagicMock()
    mock_rec_result.scalars.return_value.first.return_value = None

    mock_db_instance.execute = AsyncMock(
        side_effect=[
            mock_posts_result,  # fetch pending
            mock_dup_result,  # dup check
            mock_comp_result,  # comp check
            mock_rec_result,  # rec check
        ]
    )

    count = await pipeline_service.process_batch()

    assert count == 1
    assert mock_post.processing_status == ProcessingStatus.PROCESSED
    # 3 adds (company, recruiter, internship)
    assert mock_db_instance.add.call_count == 3


@pytest.mark.asyncio
@patch("app.services.parser.pipeline.AsyncSessionLocal")
@patch("app.services.parser.pipeline.config_cache")
async def test_process_batch_validation_error(mock_cache, mock_db, pipeline_service):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance
    mock_cache.get.return_value = 10

    # Mock RawPost without link or company
    mock_post = MagicMock()
    mock_post.id = "post-2"
    mock_post.raw_text = "Looking for an intern!"
    mock_post.company_name = None

    mock_posts_result = MagicMock()
    mock_posts_result.scalars.return_value.all.return_value = [mock_post]
    mock_db_instance.execute = AsyncMock(return_value=mock_posts_result)

    await pipeline_service.process_batch()

    assert mock_post.processing_status == ProcessingStatus.FAILED
    mock_db_instance.add.assert_called_once()  # Adds the SystemLog
