import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, asc, desc, func, or_, select
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSessionLocal
from app.models.entities import (
    Company,
    Internship,
    Notification,
    ProcessingStatus,
    Recruiter,
)
from app.schemas.dashboard import DashboardHomeStats, InternshipSortField

logger = logging.getLogger(__name__)

# Simple in-memory cache for Dashboard Home
_DASHBOARD_CACHE = {"data": None, "expires_at": 0}
CACHE_TTL = 60  # seconds


class DashboardService:
    def __init__(self):
        self.uptime_start = time.time()

    async def get_home_stats(self) -> DashboardHomeStats:
        global _DASHBOARD_CACHE
        if _DASHBOARD_CACHE["data"] and time.time() < _DASHBOARD_CACHE["expires_at"]:
            return _DASHBOARD_CACHE["data"]

        async with AsyncSessionLocal() as db:
            # Aggregate counts using efficient count queries
            total_internships = await db.scalar(
                select(func.count()).select_from(Internship)
            )
            total_companies = await db.scalar(select(func.count()).select_from(Company))
            total_recruiters = await db.scalar(
                select(func.count()).select_from(Recruiter)
            )

            # Today's date filter
            today_start = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            today_internships = await db.scalar(
                select(func.count())
                .select_from(Internship)
                .where(Internship.created_at >= today_start)
            )

            week_start = today_start - timedelta(days=today_start.weekday())
            this_week_internships = await db.scalar(
                select(func.count())
                .select_from(Internship)
                .where(Internship.created_at >= week_start)
            )

            # Notifications
            notifications_sent = await db.scalar(
                select(func.count())
                .select_from(Notification)
                .where(Notification.status == ProcessingStatus.PROCESSED)
            )
            pending_notifications = await db.scalar(
                select(func.count())
                .select_from(Internship)
                .where(
                    and_(
                        Internship.ai_status == ProcessingStatus.PROCESSED,
                        Internship.notification_status == ProcessingStatus.PENDING,
                    )
                )
            )

            # Averages
            avg_opp = await db.scalar(
                select(func.avg(Internship.opportunity_score)).select_from(Internship)
            )
            avg_conf = await db.scalar(
                select(func.avg(Internship.confidence_score)).select_from(Internship)
            )

            # Formulating output
            stats = DashboardHomeStats(
                total_internships=total_internships or 0,
                today_internships=today_internships or 0,
                this_week_internships=this_week_internships or 0,
                total_companies=total_companies or 0,
                total_recruiters=total_recruiters or 0,
                notifications_sent=notifications_sent or 0,
                pending_notifications=pending_notifications or 0,
                avg_opportunity_score=round(avg_opp or 0, 2),
                avg_confidence_score=round(avg_conf or 0, 2),
                system_health="ONLINE",
                scheduler_status="RUNNING",
                linkedin_session_status="IDLE",
            )

            # Cache it
            _DASHBOARD_CACHE["data"] = stats
            _DASHBOARD_CACHE["expires_at"] = time.time() + CACHE_TTL
            return stats

    async def get_internships(
        self,
        page: int = 1,
        size: int = 20,
        sort: InternshipSortField = InternshipSortField.NEWEST,
        status: Optional[str] = None,
        company: Optional[str] = None,
        location: Optional[str] = None,
        work_mode: Optional[str] = None,
        keyword: Optional[str] = None,
    ) -> Tuple[List[Internship], int]:

        async with AsyncSessionLocal() as db:
            query = select(Internship).options(
                selectinload(Internship.company), selectinload(Internship.recruiter)
            )

            # Filtering
            if status:
                query = query.where(Internship.status == status)
            if company:
                query = query.join(Company).where(Company.name.ilike(f"%{company}%"))
            if location:
                query = query.where(Internship.location.ilike(f"%{location}%"))
            if work_mode:
                query = query.where(Internship.work_mode.ilike(f"%{work_mode}%"))
            if keyword:
                search = f"%{keyword}%"
                query = (
                    query.outerjoin(Recruiter)
                    .outerjoin(Company)
                    .where(
                        or_(
                            Internship.title.ilike(search),
                            Internship.short_summary.ilike(search),
                            Internship.required_skills.ilike(search),
                            Company.name.ilike(search),
                            Recruiter.name.ilike(search),
                        )
                    )
                )

            # Sorting
            if sort == InternshipSortField.NEWEST:
                query = query.order_by(desc(Internship.created_at))
            elif sort == InternshipSortField.OLDEST:
                query = query.order_by(asc(Internship.created_at))
            elif sort == InternshipSortField.OPPORTUNITY_SCORE:
                query = query.order_by(desc(Internship.opportunity_score))
            elif sort == InternshipSortField.CONFIDENCE_SCORE:
                query = query.order_by(desc(Internship.confidence_score))
            elif sort == InternshipSortField.COMPANY:
                query = query.join(Company).order_by(asc(Company.name))

            # Count total (before pagination)
            count_query = select(func.count()).select_from(query.subquery())
            total = await db.scalar(count_query) or 0

            # Paginate
            query = query.offset((page - 1) * size).limit(size)
            result = await db.execute(query)
            internships = result.scalars().all()

            return internships, total

    async def get_internship_detail(self, internship_id: str) -> Optional[Internship]:
        async with AsyncSessionLocal() as db:
            query = (
                select(Internship)
                .options(
                    selectinload(Internship.company),
                    selectinload(Internship.recruiter),
                    selectinload(Internship.raw_post),
                    selectinload(Internship.notifications),
                )
                .where(Internship.id == internship_id)
            )

            result = await db.execute(query)
            return result.scalars().first()

    async def get_companies(
        self, page: int = 1, size: int = 20
    ) -> Tuple[List[Dict], int]:
        async with AsyncSessionLocal() as db:
            # Join with internships and recruiters to get counts
            query = (
                select(
                    Company,
                    func.count(Internship.id.distinct()).label("internship_count"),
                    func.count(Recruiter.id.distinct()).label("recruiter_count"),
                )
                .outerjoin(Internship, Internship.company_id == Company.id)
                .outerjoin(Recruiter, Recruiter.company_id == Company.id)
                .group_by(Company.id)
                .order_by(desc("internship_count"))
            )

            # We will use a fast count query for pagination total
            count_query = select(func.count()).select_from(Company)
            total = await db.scalar(count_query) or 0

            query = query.offset((page - 1) * size).limit(size)
            result = await db.execute(query)

            companies = []
            for comp, icount, rcount in result.all():
                companies.append(
                    {
                        "id": comp.id,
                        "name": comp.name,
                        "linkedin_url": comp.linkedin_url,
                        "internship_count": icount,
                        "recruiter_count": rcount,
                    }
                )

            return companies, total

    async def get_recruiters(
        self, page: int = 1, size: int = 20
    ) -> Tuple[List[Dict], int]:
        async with AsyncSessionLocal() as db:
            query = (
                select(Recruiter)
                .options(selectinload(Recruiter.company))
                .order_by(asc(Recruiter.name))
            )

            count_query = select(func.count()).select_from(Recruiter)
            total = await db.scalar(count_query) or 0

            query = query.offset((page - 1) * size).limit(size)
            result = await db.execute(query)
            recruiters = result.scalars().all()

            data = []
            for r in recruiters:
                data.append(
                    {
                        "id": r.id,
                        "name": r.name,
                        "linkedin_profile_url": r.linkedin_profile_url,
                        "current_role": r.current_role,
                        "company_name": r.company.name if r.company else None,
                    }
                )

            return data, total

    async def get_analytics(self) -> Dict[str, Any]:
        # Dummy analytics for now, actual implementation would require complex grouping or daily aggregations
        return {
            "daily_discoveries": {},
            "weekly_discoveries": {},
                "monthly_discoveries": {},
                "top_companies": [],
                "work_mode_distribution": {"Remote": 0, "Hybrid": 0, "Onsite": 0},
                "opportunity_score_distribution": {"High": 0, "Medium": 0, "Low": 0},
            }

    async def get_uptime(self) -> float:
        return time.time() - self.uptime_start


dashboard_service = DashboardService()
