from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.linkedin import SessionStatus


class LinkedInSessionHealth(BaseModel):
    id: str
    current_status: SessionStatus
    created_time: datetime
    last_validation: Optional[datetime]
    last_activity: Optional[datetime]
    last_reload_time: Optional[datetime]
    total_active_time: int
    validation_count: int
    failure_count: int


class ValidationResult(BaseModel):
    status: SessionStatus
    confidence_score: int = 0
    reason: Optional[str] = None
