from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class DiscoveryMetrics(BaseModel):
    posts_discovered: int
    duplicates_skipped: int
    searches_executed: int
    average_discovery_time_seconds: float
    last_successful_discovery: Optional[datetime]


class DiscoveryHealth(BaseModel):
    status: str
    last_run_status: Optional[str]
    last_run_time: Optional[datetime]


class DiscoveryRunResponse(BaseModel):
    message: str
    run_id: str
