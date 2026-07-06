from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ParserMetrics(BaseModel):
    posts_processed: int
    successful_parses: int
    failed_parses: int
    duplicates: int
    average_parse_time_seconds: float
    current_queue_size: int


class ParserHealth(BaseModel):
    status: str
    last_run: Optional[datetime]
    last_error: Optional[str]
    success_rate: float


class ParserRunResponse(BaseModel):
    message: str
    batch_size: int
    processed_count: int
