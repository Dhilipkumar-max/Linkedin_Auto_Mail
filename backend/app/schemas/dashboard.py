import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class SortOrder(str, Enum):
    ASC = "ASC"
    DESC = "DESC"


class InternshipSortField(str, Enum):
    NEWEST = "NEWEST"
    OLDEST = "OLDEST"
    OPPORTUNITY_SCORE = "OPPORTUNITY_SCORE"
    CONFIDENCE_SCORE = "CONFIDENCE_SCORE"
    COMPANY = "COMPANY"


class DashboardHomeStats(BaseModel):
    total_internships: int
    today_internships: int
    this_week_internships: int
    total_companies: int
    total_recruiters: int
    notifications_sent: int
    pending_notifications: int
    avg_opportunity_score: float
    avg_confidence_score: float
    system_health: str
    scheduler_status: str
    linkedin_session_status: str


class PaginatedResponse(BaseModel):
    total: int
    page: int
    size: int
    items: List[Any]


class InternshipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    location: Optional[str]
    status: str
    opportunity_score: Optional[int]
    confidence_score: Optional[int]
    short_summary: Optional[str]
    category: Optional[str]
    work_mode: Optional[str]
    created_at: datetime
    company_name: Optional[str] = None
    recruiter_name: Optional[str] = None


class InternshipDetailResponse(InternshipResponse):
    apply_link: Optional[str]
    linkedin_url: Optional[str]
    required_skills: Optional[str]
    preferred_skills: Optional[str]
    technology_stack: Optional[str]
    experience_level: Optional[str]
    reasoning_summary: Optional[str]
    notification_history: List[dict] = []


class CompanyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    linkedin_url: Optional[str]
    internship_count: int
    recruiter_count: int


class RecruiterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    linkedin_profile_url: str
    current_role: Optional[str]
    company_name: Optional[str]


class AnalyticsResponse(BaseModel):
    daily_discoveries: Dict[str, int]
    weekly_discoveries: Dict[str, int]
    monthly_discoveries: Dict[str, int]
    top_companies: List[Dict[str, Any]]
    work_mode_distribution: Dict[str, int]
    opportunity_score_distribution: Dict[str, int]


class HealthResponse(BaseModel):
    database: str
    scheduler: str
    linkedin_session: str
    ai_provider: str
    smtp: str
    uptime_seconds: float
