from typing import List, Any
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
