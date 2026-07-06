import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class NotificationMetrics(BaseModel):
    emails_sent: int
    emails_failed: int
    retries: int
    average_send_time_seconds: float
    daily_notifications: int
    weekly_notifications: int
    duplicates_prevented: int
    current_queue_size: int


class NotificationHealth(BaseModel):
    status: str
    smtp_connectivity: bool
    last_email_sent: Optional[datetime]
    last_failure: Optional[datetime]
    provider_status: str


class NotificationRunResponse(BaseModel):
    message: str
    processed_count: int
    sent_count: int


class NotificationLogResponse(BaseModel):
    id: uuid.UUID
    recipient: str
    subject: str
    delivery_status: str
    error_message: Optional[str]
    created_at: datetime
