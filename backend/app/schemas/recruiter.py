from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class RecruiterMetrics(BaseModel):
    recruiters_processed: int
    recruiters_created: int
    recruiters_updated: int
    duplicates_merged: int
    failures: int
    average_processing_time_seconds: float
    current_queue_size: int


class RecruiterHealth(BaseModel):
    status: str
    last_run: Optional[datetime]
    success_rate: float
    failure_rate: float
    average_runtime: float


class RecruiterRunResponse(BaseModel):
    message: str
    batch_size: int
    processed_count: int
