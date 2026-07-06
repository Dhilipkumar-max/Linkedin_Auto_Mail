from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.api.deps import get_current_user, require_admin, require_placement_officer
from app.schemas.dashboard import (
    AnalyticsResponse,
    CompanyResponse,
    DashboardHomeStats,
    HealthResponse,
    InternshipDetailResponse,
    InternshipResponse,
    InternshipSortField,
    PaginatedResponse,
    RecruiterResponse,
)
from app.services.dashboard import dashboard_service
from app.services.export import ExportService

router = APIRouter()


@router.get("/home", response_model=DashboardHomeStats)
async def get_dashboard_home(user=Depends(get_current_user)):
    return await dashboard_service.get_home_stats()


@router.get("/internships", response_model=PaginatedResponse)
async def list_internships(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    sort: InternshipSortField = Query(InternshipSortField.NEWEST),
    status: Optional[str] = None,
    company: Optional[str] = None,
    location: Optional[str] = None,
    work_mode: Optional[str] = None,
    keyword: Optional[str] = None,
    user=Depends(get_current_user),
):
    internships, total = await dashboard_service.get_internships(
        page=page,
        size=size,
        sort=sort,
        status=status,
        company=company,
        location=location,
        work_mode=work_mode,
        keyword=keyword,
    )

    items = []
    for intern in internships:
        items.append(
            InternshipResponse(
                id=intern.id,
                title=intern.title,
                location=intern.location,
                status=intern.status.value,
                opportunity_score=intern.opportunity_score,
                confidence_score=intern.confidence_score,
                short_summary=intern.short_summary,
                category=intern.category,
                work_mode=intern.work_mode,
                created_at=intern.created_at,
                company_name=intern.company.name if intern.company else None,
                recruiter_name=intern.recruiter.name if intern.recruiter else None,
            )
        )

    return PaginatedResponse(total=total, page=page, size=size, items=items)


@router.get("/internships/{internship_id}", response_model=InternshipDetailResponse)
async def get_internship_detail(internship_id: str, user=Depends(get_current_user)):
    intern = await dashboard_service.get_internship_detail(internship_id)
    if not intern:
        raise HTTPException(status_code=404, detail="Internship not found")

    return InternshipDetailResponse(
        id=intern.id,
        title=intern.title,
        location=intern.location,
        status=intern.status.value,
        opportunity_score=intern.opportunity_score,
        confidence_score=intern.confidence_score,
        short_summary=intern.short_summary,
        category=intern.category,
        work_mode=intern.work_mode,
        created_at=intern.created_at,
        company_name=intern.company.name if intern.company else None,
        recruiter_name=intern.recruiter.name if intern.recruiter else None,
        apply_link=intern.apply_link,
        linkedin_url=intern.raw_post.post_url if intern.raw_post else None,
        required_skills=intern.required_skills,
        preferred_skills=intern.preferred_skills,
        technology_stack=intern.technology_stack,
        experience_level=intern.experience_level,
        reasoning_summary=intern.reasoning_summary,
        notification_history=[
            {"sent_at": n.sent_at, "status": n.status} for n in intern.notifications
        ],
    )


@router.get("/companies", response_model=PaginatedResponse)
async def list_companies(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
):
    companies, total = await dashboard_service.get_companies(page, size)

    return PaginatedResponse(
        total=total,
        page=page,
        size=size,
        items=[CompanyResponse(**c) for c in companies],
    )


@router.get("/recruiters", response_model=PaginatedResponse)
async def list_recruiters(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
):
    recruiters, total = await dashboard_service.get_recruiters(page, size)
    return PaginatedResponse(
        total=total,
        page=page,
        size=size,
        items=[RecruiterResponse(**r) for r in recruiters],
    )


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics(user=Depends(get_current_user)):
    data = await dashboard_service.get_analytics()
    return AnalyticsResponse(**data)


@router.get("/health", response_model=HealthResponse)
async def get_health(user=Depends(require_admin)):
    uptime = await dashboard_service.get_uptime()
    # Simple proxy to mock provider states until we integrate specific modules
    return HealthResponse(
        database="ONLINE",
        scheduler="ONLINE",
        linkedin_session="IDLE",
        ai_provider="ONLINE",
        smtp="ONLINE",
        uptime_seconds=uptime,
    )


@router.get("/export")
async def export_internships(
    format: str = Query("csv", regex="^(csv|json)$"),
    sort: InternshipSortField = Query(InternshipSortField.NEWEST),
    user=Depends(require_placement_officer),
):
    # Fetch all (up to an export limit, e.g., 1000) for exporting
    internships, _ = await dashboard_service.get_internships(
        page=1, size=1000, sort=sort
    )

    if format == "csv":
        csv_data = ExportService.export_csv(internships)
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=internships.csv"},
        )
    else:
        json_data = ExportService.export_json(internships)
        return Response(
            content=json_data,
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=internships.json"},
        )
