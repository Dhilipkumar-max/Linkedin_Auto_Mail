from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.base import BaseRepository
from app.models.settings import SystemSetting
from app.schemas.settings import SystemSettingCreate, SystemSettingUpdate

class SystemSettingsRepository(BaseRepository[SystemSetting, SystemSettingCreate, SystemSettingUpdate]):
    async def get_by_key(self, db: AsyncSession, key: str) -> Optional[SystemSetting]:
        query = select(SystemSetting).where(SystemSetting.key == key)
        result = await db.execute(query)
        return result.scalars().first()

    async def get_by_category(self, db: AsyncSession, category: str) -> List[SystemSetting]:
        query = select(SystemSetting).where(SystemSetting.category == category)
        result = await db.execute(query)
        return list(result.scalars().all())

settings_repo = SystemSettingsRepository(SystemSetting)
