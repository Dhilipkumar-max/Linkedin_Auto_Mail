import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.entities import ProcessingStatus
from app.services.ai.pipeline import AIEnrichmentService
from app.services.ai.providers import MistralProvider, get_provider


@pytest.fixture
def provider():
    return MistralProvider()


@pytest.fixture
def pipeline_service():
    return AIEnrichmentService()


def test_get_provider():
    prov = get_provider("mistral")
    assert isinstance(prov, MistralProvider)

    with pytest.raises(ValueError):
        get_provider("unknown")


@pytest.mark.asyncio
async def test_gemini_provider_mock(provider):
    output, tokens, cost = await provider.enrich("Test prompt", {})
    assert output.short_summary is not None
    assert isinstance(output.required_skills, list)
    assert tokens > 0
    assert cost > 0


@pytest.mark.asyncio
@patch("app.services.ai.pipeline.AsyncSessionLocal")
@patch("app.services.ai.pipeline.config_cache")
@patch("app.services.ai.pipeline.get_provider")
async def test_process_batch_success(
    mock_get_provider, mock_cache, mock_db, pipeline_service
):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance
    mock_cache.get.return_value = 10
    mock_cache.get_all.return_value = {}

    # Mock provider
    mock_provider = AsyncMock()
    mock_output = MagicMock()
    mock_output.short_summary = "Test Summary"
    mock_output.category = "Tech"
    mock_output.required_skills = ["A"]
    mock_output.preferred_skills = ["B"]
    mock_output.technology_stack = ["C"]
    mock_output.work_mode = "Remote"
    mock_output.experience_level = "Fresher"
    mock_output.confidence_score = 100
    mock_output.opportunity_score = 90
    mock_output.reasoning_summary = "Good"

    mock_provider.enrich.return_value = (mock_output, 100, 0.01)
    mock_get_provider.return_value = mock_provider

    # Mock RawPost and Internship
    mock_raw_post = MagicMock()
    mock_raw_post.raw_text = "Some text"

    mock_intern = MagicMock()
    mock_intern.id = "intern-1"
    mock_intern.raw_post = mock_raw_post
    mock_intern.ai_prompt_hash = "different-hash"
    mock_intern.short_summary = None

    mock_posts_result = MagicMock()
    mock_posts_result.scalars.return_value.all.return_value = [mock_intern]

    mock_db_instance.execute = AsyncMock(return_value=mock_posts_result)

    count = await pipeline_service.process_batch()

    assert count == 1
    assert mock_intern.ai_status == ProcessingStatus.PROCESSED
    assert mock_intern.short_summary == "Test Summary"
    assert mock_intern.work_mode == "Remote"
    assert json.loads(mock_intern.required_skills) == ["A"]


@pytest.mark.asyncio
@patch("app.services.ai.pipeline.AsyncSessionLocal")
@patch("app.services.ai.pipeline.config_cache")
@patch("app.services.ai.pipeline.get_provider")
async def test_process_batch_cache_hit(
    mock_get_provider, mock_cache, mock_db, pipeline_service
):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance
    mock_cache.get.return_value = 10

    mock_provider = AsyncMock()
    mock_get_provider.return_value = mock_provider

    mock_raw_post = MagicMock()
    mock_raw_post.raw_text = "Some text"

    mock_intern = MagicMock()
    mock_intern.id = "intern-1"
    mock_intern.raw_post = mock_raw_post

    # Pre-compute hash
    prompt = f"Extract attributes for Internship ID: {mock_intern.id}. Raw Text: {mock_raw_post.raw_text}"
    import hashlib

    h = hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    mock_intern.ai_prompt_hash = h
    mock_intern.short_summary = "Already processed"

    mock_posts_result = MagicMock()
    mock_posts_result.scalars.return_value.all.return_value = [mock_intern]
    mock_db_instance.execute = AsyncMock(return_value=mock_posts_result)

    await pipeline_service.process_batch()

    # Provider should not be called due to cache hit
    mock_provider.enrich.assert_not_called()
    assert mock_intern.ai_status == ProcessingStatus.PROCESSED


@pytest.mark.asyncio
@patch("app.services.ai.pipeline.AsyncSessionLocal")
@patch("app.services.ai.pipeline.config_cache")
@patch("app.services.ai.pipeline.get_provider")
async def test_process_batch_failure(
    mock_get_provider, mock_cache, mock_db, pipeline_service
):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    # Mock settings so we only retry once (or zero) to speed up test
    def mock_get(key, default):
        if key == "ai.retry_count":
            return 0
        return 10

    mock_cache.get.side_effect = mock_get

    mock_provider = AsyncMock()
    mock_provider.enrich.side_effect = Exception("API Error")
    mock_get_provider.return_value = mock_provider

    mock_intern = MagicMock()
    mock_intern.raw_post = MagicMock()
    mock_intern.ai_prompt_hash = None

    mock_posts_result = MagicMock()
    mock_posts_result.scalars.return_value.all.return_value = [mock_intern]
    mock_db_instance.execute = AsyncMock(return_value=mock_posts_result)

    await pipeline_service.process_batch()

    # It failed, so status is FAILED
    assert mock_intern.ai_status == ProcessingStatus.FAILED
    mock_db_instance.add.assert_called_once()  # Logs error
