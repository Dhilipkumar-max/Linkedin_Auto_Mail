from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.linkedin import SessionStatus
from app.schemas.linkedin import ValidationResult
from app.services.linkedin.session import LinkedInSessionManager


@pytest.fixture
def session_manager():
    return LinkedInSessionManager()


@pytest.mark.asyncio
@patch("app.services.linkedin.session.AsyncSessionLocal")
async def test_session_manager_start(mock_db, session_manager):
    session_manager.provider = AsyncMock()
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    mock_result = MagicMock()
    from datetime import datetime
    mock_result.scalars.return_value.first.return_value = MagicMock(
        created_time=datetime.utcnow()
    )
    mock_db_instance.execute = AsyncMock(return_value=mock_result)

    await session_manager.start_session()

    assert session_manager.is_running is True
    session_manager.provider.start.assert_awaited_once()


@pytest.mark.asyncio
async def test_session_manager_start_already_running(session_manager):
    session_manager.is_running = True

    with pytest.raises(RuntimeError) as exc_info:
        await session_manager.start_session()

    assert "already running" in str(exc_info.value)


@pytest.mark.asyncio
@patch("app.services.linkedin.session.AsyncSessionLocal")
async def test_session_manager_stop(mock_db, session_manager):
    session_manager.is_running = True
    session_manager.provider = AsyncMock()

    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = MagicMock(
        last_activity=MagicMock(), total_active_time=0
    )
    mock_db_instance.execute = AsyncMock(return_value=mock_result)

    await session_manager.stop_session()

    assert session_manager.is_running is False
    session_manager.provider.stop.assert_awaited_once()


@pytest.mark.asyncio
async def test_session_manager_validate_not_running(session_manager):
    session_manager.is_running = False

    with pytest.raises(RuntimeError) as exc_info:
        await session_manager.validate_session()

    assert "not running" in str(exc_info.value)


@pytest.mark.asyncio
@patch("app.services.linkedin.session.SessionHealthService")
@patch("app.services.linkedin.session.AsyncSessionLocal")
async def test_session_manager_validate_success(mock_db, mock_health, session_manager):
    session_manager.is_running = True
    session_manager.provider = AsyncMock()
    session_manager.provider.get_page = AsyncMock(return_value=AsyncMock())

    mock_health.validate_session = AsyncMock(return_value=(SessionStatus.VALID, 100))

    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = MagicMock()
    mock_db_instance.execute = AsyncMock(return_value=mock_result)

    result = await session_manager.validate_session()

    assert isinstance(result, ValidationResult)
    assert result.status == SessionStatus.VALID
    assert result.confidence_score == 100
    mock_health.validate_session.assert_awaited_once()


@pytest.mark.asyncio
@patch("app.services.linkedin.session.SessionHealthService")
@patch("app.services.linkedin.session.AsyncSessionLocal")
async def test_session_manager_validate_recovery_flow(
    mock_db, mock_health, session_manager
):
    session_manager.is_running = True
    session_manager.provider = AsyncMock()
    session_manager.provider.get_page = AsyncMock(return_value=AsyncMock())

    mock_health.validate_session = AsyncMock(
        side_effect=[
            (SessionStatus.LOGIN_REQUIRED, 100),
            (SessionStatus.LOGIN_REQUIRED, 100),
            (SessionStatus.EXPIRED, 100),
        ]
    )

    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    mock_result = MagicMock()
    from datetime import datetime
    mock_result.scalars.return_value.first.return_value = MagicMock(
        created_time=datetime.utcnow()
    )
    mock_db_instance.execute = AsyncMock(return_value=mock_result)

    session_manager.start_session = AsyncMock()
    session_manager.stop_session = AsyncMock()

    result = await session_manager.validate_session()

    assert result.status == SessionStatus.EXPIRED
    assert mock_health.validate_session.call_count == 3
    session_manager.start_session.assert_awaited_once()
    session_manager.stop_session.assert_awaited_once()
