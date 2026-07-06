from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.entities import ProcessingStatus
from app.services.notifications.pipeline import NotificationPipelineService
from app.services.notifications.providers import SMTPProvider, get_email_provider


@pytest.fixture
def provider():
    return SMTPProvider()


@pytest.fixture
def pipeline_service():
    return NotificationPipelineService()


def test_get_provider():
    prov = get_email_provider()
    assert isinstance(prov, SMTPProvider)


@pytest.mark.asyncio
async def test_smtp_provider_mock(provider):
    # Using localhost mocks the send
    success = await provider.send_email(
        "test@test.com", "Subj", "HTML", "TEXT", {"notification.smtp.host": "localhost"}
    )
    assert success is True

    connected = await provider.check_connectivity(
        {"notification.smtp.host": "localhost"}
    )
    assert connected is True


@pytest.mark.asyncio
@patch("app.services.notifications.pipeline.AsyncSessionLocal")
@patch("app.services.notifications.pipeline.config_cache")
@patch("app.services.notifications.pipeline.get_email_provider")
async def test_process_batch_success(
    mock_get_provider, mock_cache, mock_db, pipeline_service
):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    def mock_get(key, default=None):
        if key == "notification.enabled.immediate":
            return "True"
        if key == "notification.opportunity_threshold":
            return 75
        if key == "notification.retry_count":
            return 3
        if key == "notification.recipients":
            return "admin@test.com"
        return default

    mock_cache.get.side_effect = mock_get
    mock_cache.get_all.return_value = {}

    mock_provider = AsyncMock()
    mock_provider.send_email.return_value = True
    mock_get_provider.return_value = mock_provider

    # Mock Internship
    mock_intern = MagicMock()
    mock_intern.id = "intern-1"
    mock_intern.opportunity_score = 80  # Above threshold
    mock_intern.title = "Test Intern"
    mock_intern.company.name = "Test Co"

    mock_posts_result = MagicMock()
    mock_posts_result.scalars.return_value.all.return_value = [mock_intern]

    # Mock duplicate check (no existing notification)
    mock_dup_result = MagicMock()
    mock_dup_result.scalars.return_value.first.return_value = None

    mock_db_instance.execute = AsyncMock(
        side_effect=[
            mock_posts_result,  # fetch eligible
            mock_dup_result,  # duplicate check
        ]
    )

    processed, sent = await pipeline_service.process_batch()

    assert processed == 1
    assert sent == 1
    assert mock_intern.notification_status == ProcessingStatus.PROCESSED
    mock_provider.send_email.assert_called_once()
    assert mock_db_instance.add.call_count == 2  # 1 Notification, 1 EmailLog


@pytest.mark.asyncio
@patch("app.services.notifications.pipeline.AsyncSessionLocal")
@patch("app.services.notifications.pipeline.config_cache")
@patch("app.services.notifications.pipeline.get_email_provider")
async def test_process_batch_below_threshold(
    mock_get_provider, mock_cache, mock_db, pipeline_service
):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    def mock_get(key, default=None):
        if key == "notification.enabled.immediate":
            return "True"
        if key == "notification.opportunity_threshold":
            return 75
        return default

    mock_cache.get.side_effect = mock_get

    mock_intern = MagicMock()
    mock_intern.opportunity_score = 50  # Below threshold

    mock_posts_result = MagicMock()
    mock_posts_result.scalars.return_value.all.return_value = [mock_intern]
    mock_db_instance.execute = AsyncMock(return_value=mock_posts_result)

    processed, sent = await pipeline_service.process_batch()

    assert processed == 1
    assert sent == 0
    assert mock_intern.notification_status == ProcessingStatus.PROCESSED
