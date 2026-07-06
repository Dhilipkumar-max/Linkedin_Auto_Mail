from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.dashboard import DashboardHomeStats, InternshipSortField
from app.services.dashboard import DashboardService


@pytest.fixture
def dashboard_service():
    return DashboardService()


@pytest.mark.asyncio
@patch("app.services.dashboard.AsyncSessionLocal")
async def test_get_home_stats(mock_db, dashboard_service):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    # Mocking the 9 scalar calls
    mock_db_instance.scalar.side_effect = [
        100,  # total internships
        10,  # total companies
        20,  # total recruiters
        5,  # today internships
        50,  # this week internships
        30,  # notifications sent
        2,  # pending notifications
        85.5,  # avg opp score
        90.0,  # avg conf score
    ]

    stats = await dashboard_service.get_home_stats()

    assert isinstance(stats, DashboardHomeStats)
    assert stats.total_internships == 100
    assert stats.total_companies == 10
    assert stats.avg_opportunity_score == 85.5
    assert stats.pending_notifications == 2

    # Test caching (should return same object without hitting DB again)
    stats2 = await dashboard_service.get_home_stats()
    assert stats2 is stats
    assert mock_db_instance.scalar.call_count == 9


@pytest.mark.asyncio
@patch("app.services.dashboard.AsyncSessionLocal")
async def test_get_internships(mock_db, dashboard_service):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    # Mock scalar for total count
    mock_db_instance.scalar.return_value = 1

    # Mock internship result
    mock_intern = MagicMock()
    mock_intern.title = "Test"

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [mock_intern]
    mock_db_instance.execute.return_value = mock_result

    interns, total = await dashboard_service.get_internships(
        page=1, size=10, sort=InternshipSortField.NEWEST, keyword="Software"
    )

    assert total == 1
    assert len(interns) == 1
    assert interns[0].title == "Test"


@pytest.mark.asyncio
@patch("app.services.dashboard.AsyncSessionLocal")
async def test_get_companies(mock_db, dashboard_service):
    mock_db_instance = AsyncMock()
    mock_db.return_value.__aenter__.return_value = mock_db_instance

    mock_db_instance.scalar.return_value = 1

    mock_company = MagicMock()
    mock_company.id = "comp1"
    mock_company.name = "Test Co"
    mock_company.linkedin_url = "http"

    mock_result = MagicMock()
    mock_result.all.return_value = [(mock_company, 5, 2)]
    mock_db_instance.execute.return_value = mock_result

    companies, total = await dashboard_service.get_companies()

    assert total == 1
    assert len(companies) == 1
    assert companies[0]["name"] == "Test Co"
    assert companies[0]["internship_count"] == 5
