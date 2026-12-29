"""Public candidate-facing job listings (published jobs only)."""

import math

from fastapi import APIRouter, Depends, Query
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.session import get_db
from app.models import Job
from app.schemas.job import JobListResponse, JobResponse

router = APIRouter(prefix="/public/jobs", tags=["public-jobs"])


@router.get("", response_model=JobListResponse)
def list_public_jobs(
    q: str | None = Query(default=None, max_length=200),
    category: str | None = Query(default=None, max_length=80),
    employment_type: str | None = Query(default=None, max_length=40),
    experience_level: str | None = Query(default=None, max_length=40),
    location: str | None = Query(default=None, max_length=200),
    is_remote: bool | None = Query(default=None),
    sort_by: str = Query(default="published_at", pattern="^(published_at|title|salary_max|created_at)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> JobListResponse:
    query = db.query(Job).filter(Job.status == "published")

    if q:
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(Job.title.ilike(term), Job.description.ilike(term), Job.requirements.ilike(term))
        )
    if category:
        query = query.filter(Job.category == category)
    if employment_type:
        query = query.filter(Job.employment_type == employment_type)
    if experience_level:
        query = query.filter(Job.experience_level == experience_level)
    if location:
        query = query.filter(Job.location.ilike(f"%{location.strip()}%"))
    if is_remote is not None:
        query = query.filter(Job.is_remote.is_(is_remote))

    total = query.count()
    sort_col = getattr(Job, sort_by, Job.published_at)
    order_fn = asc if sort_order == "asc" else desc
    items = query.order_by(order_fn(sort_col)).offset((page - 1) * page_size).limit(page_size).all()
    pages = max(1, math.ceil(total / page_size))

    return JobListResponse(
        items=[JobResponse.model_validate(j) for j in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/{job_id}", response_model=JobResponse)
def get_public_job(job_id: str, db: Session = Depends(get_db)) -> Job:
    job = db.query(Job).filter(Job.id == job_id, Job.status == "published").first()
    if not job:
        raise NotFoundError("Job")
    return job
