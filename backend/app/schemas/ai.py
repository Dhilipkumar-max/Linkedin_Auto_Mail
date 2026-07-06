from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class AIEnrichmentOutput(BaseModel):
    short_summary: str = Field(
        description="Short summary of the internship (2-4 sentences)"
    )
    category: str = Field(
        description="Internship category (e.g. Software Engineering, Data Science)"
    )
    required_skills: List[str] = Field(description="List of required skills")
    preferred_skills: List[str] = Field(description="List of preferred skills")
    technology_stack: List[str] = Field(description="List of technologies mentioned")
    work_mode: str = Field(description="Remote, Hybrid, On-site, or Unknown")
    experience_level: str = Field(
        description="Fresher, Student, Experienced, or Unknown"
    )
    confidence_score: int = Field(
        description="Confidence score of the extraction (0-100)"
    )
    opportunity_score: int = Field(description="Opportunity score (0-100)")
    reasoning_summary: str = Field(
        description="Short explanation of the opportunity score"
    )


class AIMetrics(BaseModel):
    requests: int
    successful_requests: int
    failed_requests: int
    average_latency_seconds: float
    average_cost_estimate: float
    token_usage: int
    retries: int
    cache_hit_rate: float
    current_queue_size: int


class AIHealth(BaseModel):
    status: str
    provider: str
    model: str
    last_run: Optional[datetime]
    average_response_time: float
    failure_rate: float


class AIRunResponse(BaseModel):
    message: str
    batch_size: int
    processed_count: int
