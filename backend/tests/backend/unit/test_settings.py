import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
from app.services.settings import SystemSettingsService
from app.models.settings import SettingCategory

@pytest.mark.asyncio
async def test_settings_reset(db_session: AsyncSession):
    settings = await SystemSettingsService.reset_to_defaults(db_session)
    assert len(settings) >= 6
    
    ai_provider = await SystemSettingsService.get_by_key(db_session, "ai.provider")
    assert ai_provider.value == "openai"
    assert ai_provider.default_value == "openai"
    assert ai_provider.category == SettingCategory.AI

@pytest.mark.asyncio
async def test_update_valid_setting(db_session: AsyncSession):
    await SystemSettingsService.reset_to_defaults(db_session)
    
    updated = await SystemSettingsService.update_by_key(db_session, "ai.temperature", 0.5)
    assert updated.value == 0.5

@pytest.mark.asyncio
async def test_update_invalid_setting_type(db_session: AsyncSession):
    await SystemSettingsService.reset_to_defaults(db_session)
    
    with pytest.raises(HTTPException) as exc:
        await SystemSettingsService.update_by_key(db_session, "ai.temperature", "hot")
    assert exc.value.status_code == 422

@pytest.mark.asyncio
async def test_update_invalid_setting_range(db_session: AsyncSession):
    await SystemSettingsService.reset_to_defaults(db_session)
    
    with pytest.raises(HTTPException) as exc:
        await SystemSettingsService.update_by_key(db_session, "ai.temperature", 2.0)
    assert exc.value.status_code == 422

@pytest.mark.asyncio
async def test_update_invalid_setting_enum(db_session: AsyncSession):
    await SystemSettingsService.reset_to_defaults(db_session)
    
    with pytest.raises(HTTPException) as exc:
        await SystemSettingsService.update_by_key(db_session, "app.log_level", "SUPER_DEBUG")
    assert exc.value.status_code == 422

@pytest.mark.asyncio
async def test_update_invalid_setting_regex(db_session: AsyncSession):
    await SystemSettingsService.reset_to_defaults(db_session)
    
    with pytest.raises(HTTPException) as exc:
        await SystemSettingsService.update_by_key(db_session, "scheduler.cron", "invalid cron")
    assert exc.value.status_code == 422
