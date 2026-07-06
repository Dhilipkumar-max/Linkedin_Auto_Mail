from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.linkedin import SessionStatus
from app.schemas.linkedin import ValidationResult
from app.services.linkedin.discovery import OpportunityDiscoveryService


@pytest.fixture
def discovery_service():
    return OpportunityDiscoveryService()


@pytest.mark.asyncio
@patch("app.services.linkedin.discovery.AsyncSessionLocal")
async def test_get_health_healthy(mock_db, discovery_service):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = MagicMock(status="COMPLETED")
    mock_db_instance.execute = AsyncMock(return_value=mock_result)

    health = await discovery_service.get_health()
    assert health["status"] == "HEALTHY"


@pytest.mark.asyncio
@patch("app.services.linkedin.discovery.AsyncSessionLocal")
@patch("app.services.linkedin.discovery.config_cache")
async def test_execute_discovery_workflow_invalid_session(
    mock_cache, mock_db, discovery_service
):
    # Mock run
    mock_run = MagicMock(status="RUNNING")

    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = mock_run
    mock_db_instance.execute = AsyncMock(return_value=mock_result)

    # Mock session manager failure
    discovery_service.session_manager = MagicMock()
    discovery_service.session_manager.validate_session = AsyncMock(
        return_value=ValidationResult(
            status=SessionStatus.EXPIRED, confidence_score=100
        )
    )

    await discovery_service._execute_discovery_workflow("some-id")

    # Ensure it fails and logs error
    assert mock_run.status == "FAILED"
    assert "Session state invalid" in mock_run.error_message


@pytest.mark.asyncio
@patch("app.services.linkedin.discovery.AsyncSessionLocal")
@patch("app.services.linkedin.discovery.config_cache")
@patch("asyncio.sleep", new_callable=AsyncMock)
async def test_search_and_extract(mock_sleep, mock_cache, mock_db, discovery_service):
    mock_db_instance = AsyncMock()
    mock_run = MagicMock(searches_executed=0, duplicates_skipped=0, posts_discovered=0)

    # Mock page
    mock_page = AsyncMock()
    mock_el = AsyncMock()
    mock_el.evaluate = AsyncMock(return_value="<html></html>")
    mock_el.inner_text = AsyncMock(return_value="Test post")
    mock_el.get_attribute = AsyncMock(return_value="urn:li:activity:123")

    # Mock nested locators (author, time)
    mock_nested = MagicMock()
    mock_nested.count = AsyncMock(return_value=1)
    mock_nested.first.inner_text = AsyncMock(return_value="Author")
    mock_nested.first.get_attribute = AsyncMock(return_value="http://url")
    mock_el.locator = MagicMock(return_value=mock_nested)
    
    mock_locator = MagicMock()
    mock_locator.all = AsyncMock(return_value=[mock_el])
    mock_page.locator = MagicMock(return_value=mock_locator)

    # Mock DB query to return None (meaning no duplicate exists)
    mock_exists_result = MagicMock()
    mock_exists_result.scalars.return_value.first.return_value = None
    mock_db_instance.execute = AsyncMock(return_value=mock_exists_result)

    discovered, dups = await discovery_service._search_and_extract(
        mock_page, mock_db_instance, mock_run, "keyword", "location", 0, 10, "Keyword"
    )

    assert discovered == 1
    assert dups == 0
    mock_db_instance.add.assert_called_once()
