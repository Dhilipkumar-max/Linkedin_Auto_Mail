from typing import Any, Optional, Dict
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
