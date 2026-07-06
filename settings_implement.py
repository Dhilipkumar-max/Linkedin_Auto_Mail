import os

base_dir = r"d:\React\Internship Retrive"

files = {}

files["backend/app/models/settings.py"] = """import uuid
from enum import Enum as PyEnum
from typing import Optional, Any
from sqlalchemy import String, Enum, Uuid, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, UUIDMixin, TimestampMixin

class SettingCategory(str, PyEnum):
    LINKEDIN = "LINKEDIN"
    AI = "AI"
    SCHEDULER = "SCHEDULER"
    EMAIL = "EMAIL"
    NOTIFICATIONS = "NOTIFICATIONS"
    DASHBOARD = "DASHBOARD"
    APPLICATION = "APPLICATION"

class SystemSetting(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "system_settings"
    
    key: Mapped[str] = mapped_column(String, unique=True, index=True)
    value: Mapped[Any] = mapped_column(JSON)
    category: Mapped[SettingCategory] = mapped_column(Enum(SettingCategory), index=True)
    description: Mapped[str] = mapped_column(String)
    default_value: Mapped[Any] = mapped_column(JSON)
    validation_rules: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    
    updated_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
"""

files["backend/app/schemas/settings.py"] = """from typing import Any, Optional, Dict
from pydantic import BaseModel
from app.schemas.base import BaseSchema, UUIDSchema, TimestampSchema
from app.models.settings import SettingCategory

class SystemSettingBase(BaseSchema):
    key: str
    value: Any
    category: SettingCategory
    description: str
    default_value: Any
    validation_rules: Optional[Dict[str, Any]] = None

class SystemSettingCreate(SystemSettingBase):
    pass

class SystemSettingUpdate(BaseModel):
    value: Any

class SystemSettingResponse(SystemSettingBase, UUIDSchema, TimestampSchema):
    pass
"""

files["backend/app/repositories/settings.py"] = """from typing import Optional, List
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
"""

files["backend/app/services/settings.py"] = """from typing import List, Any, Optional
import re
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.models.settings import SystemSetting, SettingCategory
from app.schemas.settings import SystemSettingUpdate
from app.repositories.settings import settings_repo
from app.models.user import User

DEFAULT_SETTINGS = [
    {"key": "linkedin.search_interval", "value": 3600, "category": SettingCategory.LINKEDIN, "description": "Search interval in seconds", "default_value": 3600, "validation_rules": {"type": "int", "min": 60, "max": 86400}},
    {"key": "linkedin.max_posts_per_run", "value": 50, "category": SettingCategory.LINKEDIN, "description": "Max posts to fetch per run", "default_value": 50, "validation_rules": {"type": "int", "min": 1, "max": 500}},
    {"key": "ai.provider", "value": "openai", "category": SettingCategory.AI, "description": "AI provider", "default_value": "openai", "validation_rules": {"type": "enum", "values": ["openai", "gemini", "anthropic"]}},
    {"key": "ai.temperature", "value": 0.2, "category": SettingCategory.AI, "description": "AI temperature", "default_value": 0.2, "validation_rules": {"type": "float", "min": 0.0, "max": 1.0}},
    {"key": "scheduler.cron", "value": "0 * * * *", "category": SettingCategory.SCHEDULER, "description": "Cron expression", "default_value": "0 * * * *", "validation_rules": {"type": "regex", "pattern": r"^(.+ ){4}.+$"}},
    {"key": "app.log_level", "value": "INFO", "category": SettingCategory.APPLICATION, "description": "Logging level", "default_value": "INFO", "validation_rules": {"type": "enum", "values": ["DEBUG", "INFO", "WARN", "ERROR"]}},
]

class SystemSettingsService:
    @staticmethod
    def validate_value(value: Any, rules: Optional[dict]) -> None:
        if not rules:
            return
        
        expected_type = rules.get("type")
        if expected_type == "int":
            if not isinstance(value, int): raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Value must be an integer")
            if "min" in rules and value < rules["min"]: raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Min value is {rules['min']}")
            if "max" in rules and value > rules["max"]: raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Max value is {rules['max']}")
        elif expected_type == "float":
            if not isinstance(value, (int, float)): raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Value must be a number")
            if "min" in rules and value < rules["min"]: raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Min value is {rules['min']}")
            if "max" in rules and value > rules["max"]: raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Max value is {rules['max']}")
        elif expected_type == "enum":
            if value not in rules.get("values", []): raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Value must be one of {rules['values']}")
        elif expected_type == "regex":
            if not isinstance(value, str) or not re.match(rules.get("pattern", ""), value): raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Value does not match format")

    @staticmethod
    async def get_all(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[SystemSetting]:
        return await settings_repo.get_multi(db, skip=skip, limit=limit)

    @staticmethod
    async def get_by_key(db: AsyncSession, key: str) -> SystemSetting:
        setting = await settings_repo.get_by_key(db, key)
        if not setting:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Setting not found")
        return setting

    @staticmethod
    async def update_by_key(db: AsyncSession, key: str, value_in: Any, current_user: Optional[User] = None) -> SystemSetting:
        setting = await SystemSettingsService.get_by_key(db, key)
        
        SystemSettingsService.validate_value(value_in, setting.validation_rules)
        
        db_obj = await settings_repo.update(db, db_obj=setting, obj_in={"value": value_in})
        if current_user:
            db_obj.updated_by = current_user.id
            db.add(db_obj)
            await db.commit()
            await db.refresh(db_obj)
            
        return db_obj

    @staticmethod
    async def reset_to_defaults(db: AsyncSession) -> List[SystemSetting]:
        for conf in DEFAULT_SETTINGS:
            existing = await settings_repo.get_by_key(db, conf["key"])
            if existing:
                await settings_repo.update(db, db_obj=existing, obj_in={"value": conf["default_value"]})
            else:
                db_obj = SystemSetting(**conf)
                db.add(db_obj)
        await db.commit()
        return await settings_repo.get_multi(db, skip=0, limit=100)
"""

files["backend/app/api/settings.py"] = """from typing import List, Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db_session
from app.schemas.settings import SystemSettingUpdate, SystemSettingResponse
from app.services.settings import SystemSettingsService

router = APIRouter()

@router.get("/", response_model=List[SystemSettingResponse])
async def get_settings(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db_session)):
    return await SystemSettingsService.get_all(db, skip=skip, limit=limit)

@router.get("/{key}", response_model=SystemSettingResponse)
async def get_setting(key: str, db: AsyncSession = Depends(get_db_session)):
    return await SystemSettingsService.get_by_key(db, key)

@router.patch("/{key}", response_model=SystemSettingResponse)
async def update_setting(key: str, payload: SystemSettingUpdate, db: AsyncSession = Depends(get_db_session)):
    return await SystemSettingsService.update_by_key(db, key, payload.value)

@router.post("/reset", response_model=List[SystemSettingResponse])
async def reset_settings(db: AsyncSession = Depends(get_db_session)):
    return await SystemSettingsService.reset_to_defaults(db)
"""

files["backend/app/models/__init__.py"] = """from app.models.base import Base
from app.models.entities import Company, Recruiter, RawPost, Internship, Notification, EmailLog, SystemLog
from app.models.user import User, UserRole
from app.models.settings import SystemSetting, SettingCategory

__all__ = ["Base", "Company", "Recruiter", "RawPost", "Internship", "Notification", "EmailLog", "SystemLog", "User", "UserRole", "SystemSetting", "SettingCategory"]
"""

files["backend/app/main.py"] = """import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.logger import setup_logger
from app.core.constants import PROJECT_NAME, API_PREFIX
from app.health.router import router as health_router
from app.api.users import router as users_router
from app.api.settings import router as settings_router

setup_logger()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title=PROJECT_NAME,
    version=settings.app_version,
    description="Backend API for internwatch-ai"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=API_PREFIX, tags=["Health"])
app.include_router(users_router, prefix=f"{API_PREFIX}/users", tags=["Users"])
app.include_router(settings_router, prefix=f"{API_PREFIX}/settings", tags=["Settings"])

@app.on_event("startup")
async def startup_event() -> None:
    logger.info("Application starting up", extra={"environment": settings.environment})
"""

files["backend/tests/backend/unit/test_settings.py"] = """import pytest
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
"""

for filepath, content in files.items():
    full_path = os.path.join(base_dir, filepath)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content)
