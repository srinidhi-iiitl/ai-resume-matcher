from typing import Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.rate_limit import check_rate_limit
from app.db.models import JobDescriptionRecord, ResumeRecord, User
from app.db.session import get_db
from app.services.job_discovery import search_and_rank_jobs

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


class JobSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=120)
    location: str = Field("India", max_length=100)
    country: str = Field("in", max_length=5)
    work_mode: str = Field("all", pattern="^(all|remote|hybrid|on-site)$")
    employment_type: str = Field("all", pattern="^(all|INTERN|FULLTIME|PARTTIME|CONTRACTOR)$")
    date_posted: str = Field("all", pattern="^(all|today|3days|week|month)$")
    experience_level: str = Field("all", pattern="^(all|intern|entry|mid|senior)$")
    page: int = Field(1, ge=1, le=10)
    cursor: Optional[str] = Field(None, max_length=600)
    limit: int = Field(10, ge=1, le=25)
    resume_id: Optional[str] = None


class SaveDiscoveredJobRequest(BaseModel):
    title: str = Field(..., max_length=180)
    company: str = Field("", max_length=140)
    description: str = Field(..., min_length=10, max_length=40000)
    apply_url: str = Field("", max_length=500)
    source: str = Field("", max_length=80)
    location: str = Field("", max_length=120)


@router.post("/search")
def discover_jobs(
    payload: JobSearchRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="jobs", limit_override=15)
    parsed = None
    if payload.resume_id:
        rec = db.query(ResumeRecord).filter(ResumeRecord.id == payload.resume_id).first()
        if rec and (not rec.user_id or (user and rec.user_id == user.id)):
            parsed = rec.parsed_json
    return search_and_rank_jobs(
        query=payload.query,
        location=payload.location,
        country=payload.country,
        work_mode=payload.work_mode,
        employment_type=payload.employment_type,
        date_posted=payload.date_posted,
        experience_level=payload.experience_level,
        page=payload.page,
        cursor=payload.cursor,
        limit=payload.limit,
        resume_parsed=parsed,
    )


@router.post("/save", status_code=201)
def save_job_listing(
    payload: SaveDiscoveredJobRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    raw_text = f"{payload.title} at {payload.company} ({payload.location})\nSource: {payload.source}\nApply: {payload.apply_url}\n\n{payload.description}"
    rec = JobDescriptionRecord(
        user_id=user.id if user else None,
        title=payload.title[:180],
        company=payload.company[:140] or None,
        raw_text=raw_text,
        analysis_json={"source": payload.source, "apply_url": payload.apply_url, "location": payload.location},
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"saved": True, "id": rec.id}
