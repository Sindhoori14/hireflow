"""Job posting management endpoints (tenant-scoped)."""

from datetime import datetime, timezone
import re

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_primary_org_id, verify_org_membership
from app.core.errors import AppError, ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import Job, JobSkill, Skill, User
from app.schemas.job import JobCreate, JobListResponse, JobResponse, JobSkillInput, JobUpdate
from app.services.job_service import _escape_like

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "job"


def _sync_job_skills(job: Job, skills: list[JobSkillInput], db: Session) -> None:
    db.query(JobSkill).filter(JobSkill.job_id == job.id).delete()
    seen: set[str] = set()
    for item in skills:
        norm = item.name.strip().lower()
        if not norm or norm in seen:
            continue
        seen.add(norm)
        skill = db.query(Skill).filter(Skill.normalized_name == norm).first()
        if not skill:
            skill = Skill(name=item.name.strip(), normalized_name=norm)
            db.add(skill)
            db.flush()
        db.add(JobSkill(job_id=job.id, skill_id=skill.id, is_required=item.is_required, weight=item.weight))


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Job:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can create jobs")
    org_id = get_primary_org_id(current_user, db)
    if not org_id:
        raise AppError("User does not belong to any organization", code="no_organization")
    if payload.salary_min is not None and payload.salary_max is not None and payload.salary_min > payload.salary_max:
        raise AppError("salary_min cannot exceed salary_max", code="invalid_salary_range")

    job = Job(
        organization_id=org_id,
        created_by_id=current_user.id,
        hiring_manager_id=payload.hiring_manager_id,
        title=payload.title.strip(),
        slug=_slugify(payload.title),
        description=payload.description,
        requirements=payload.requirements,
        responsibilities=payload.responsibilities,
        category=payload.category,
        employment_type=payload.employment_type,
        experience_level=payload.experience_level,
        min_years_experience=payload.min_years_experience,
        location=payload.location,
        is_remote=payload.is_remote,
        salary_min=payload.salary_min,
        salary_max=payload.salary_max,
        currency=payload.currency.upper(),
        status="draft",
    )
    db.add(job)
    db.flush()
    _sync_job_skills(job, payload.skills, db)
    db.commit()
    db.refresh(job)
    return job


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Job:
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise NotFoundError("Job")
    if current_user.role != "candidate":
        verify_org_membership(job.organization_id, current_user, db)
    elif job.status != "published":
        raise NotFoundError("Job")
    return job


@router.patch("/{job_id}", response_model=JobResponse)
def update_job(
    job_id: str,
    payload: JobUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Job:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can edit jobs")
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise NotFoundError("Job")
    verify_org_membership(job.organization_id, current_user, db)

    data = payload.model_dump(exclude_unset=True)
    skills = data.pop("skills", None)
    for field, value in data.items():
        if field == "title" and value:
            job.slug = _slugify(value)
        setattr(job, field, value)
    if job.salary_min is not None and job.salary_max is not None and job.salary_min > job.salary_max:
        raise AppError("salary_min cannot exceed salary_max", code="invalid_salary_range")
    if skills is not None:
        _sync_job_skills(job, [JobSkillInput(**s) for s in skills], db)
    db.commit()
    db.refresh(job)
    return job


@router.post("/{job_id}/archive", response_model=JobResponse)
def archive_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Job:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can archive jobs")
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise NotFoundError("Job")
    verify_org_membership(job.organization_id, current_user, db)
    job.status = "archived"
    job.archived_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(job)
    return job


@router.get("/meta/options")
def get_job_metadata() -> dict[str, object]:
    from app.schemas.job_metadata import EMPLOYMENT_TYPES, EXPERIENCE_LEVELS, JOB_CATEGORIES

    return {
        "categories": JOB_CATEGORIES,
        "employment_types": EMPLOYMENT_TYPES,
        "experience_levels": EXPERIENCE_LEVELS,
    }


@router.post("/{job_id}/publish", response_model=JobResponse)
def publish_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Job:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can publish jobs")
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise NotFoundError("Job")
    verify_org_membership(job.organization_id, current_user, db)
    if job.status == "archived":
        raise AppError("Archived jobs cannot be published", code="invalid_transition")
    job.status = "published"
    job.published_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(job)
    return job


@router.post("/{job_id}/unpublish", response_model=JobResponse)
def unpublish_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Job:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can unpublish jobs")
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise NotFoundError("Job")
    verify_org_membership(job.organization_id, current_user, db)
    job.status = "draft"
    db.commit()
    db.refresh(job)
    return job


@router.post("/{job_id}/duplicate", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def duplicate_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Job:
    """Duplicate an existing organization job as a new draft template copy including skills."""
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can duplicate jobs")
    source = db.query(Job).filter(Job.id == job_id).first()
    if not source:
        raise NotFoundError("Job")
    verify_org_membership(source.organization_id, current_user, db)

    copy_title = f"{source.title} (Copy)"
    copy_job = Job(
        organization_id=source.organization_id,
        created_by_id=current_user.id,
        title=copy_title,
        slug=_slugify(copy_title),
        description=source.description,
        requirements=source.requirements,
        category=source.category,
        employment_type=source.employment_type,
        experience_level=source.experience_level,
        location=source.location,
        is_remote=source.is_remote,
        salary_min=source.salary_min,
        salary_max=source.salary_max,
        currency=source.currency,
        min_years_experience=source.min_years_experience,
        status="draft",
    )
    db.add(copy_job)
    db.flush()

    source_skills = db.query(JobSkill).filter(JobSkill.job_id == source.id).all()
    for sk in source_skills:
        db.add(
            JobSkill(
                job_id=copy_job.id,
                skill_id=sk.skill_id,
                is_required=sk.is_required,
                weight=sk.weight,
            )
        )
    db.commit()
    db.refresh(copy_job)
    return copy_job


@router.get("", response_model=JobListResponse)
def list_org_jobs(
    q: str | None = Query(default=None, max_length=200),
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None),
    employment_type: str | None = Query(default=None),
    sort_by: str = Query(default="created_at", pattern="^(created_at|title|status|published_at)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobListResponse:
    import math

    org_id = get_primary_org_id(current_user, db)
    if not org_id:
        return JobListResponse(items=[], total=0, page=page, page_size=page_size, pages=1)
    query = db.query(Job).filter(Job.organization_id == org_id)
    if q and q.strip():
        term = f"%{_escape_like(q.strip())}%"
        query = query.filter(or_(Job.title.ilike(term, escape="\\"), Job.description.ilike(term, escape="\\")))
    if status_filter:
        query = query.filter(Job.status == status_filter)
    if category:
        query = query.filter(Job.category == category)
    if employment_type:
        query = query.filter(Job.employment_type == employment_type)

    total = query.count()
    sort_col = getattr(Job, sort_by, Job.created_at)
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
