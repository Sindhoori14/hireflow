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
