from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, ConfigDict

class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

class UUIDSchema(BaseSchema):
    id: UUID

class TimestampSchema(BaseSchema):
    created_at: datetime
    updated_at: datetime

class SoftDeleteSchema(BaseSchema):
    deleted_at: Optional[datetime] = None
