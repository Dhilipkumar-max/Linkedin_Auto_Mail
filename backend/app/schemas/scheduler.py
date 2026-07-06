from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class JobInfo(BaseModel):
    id: str
    name: str
    next_run_time: Optional[datetime]
    is_paused: bool


class SchedulerStatus(BaseModel):
    running: bool
    paused: bool
    jobs_registered: int
    last_execution: Optional[datetime]
