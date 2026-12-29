"""Job application submission, lifecycle, and history endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import Application, ApplicationStatusHistory, CandidateProfile, Job, Resume, User
from app.schemas.candidate import (
    ApplicationCreate,
    ApplicationHistoryItem,
    ApplicationResponse,
    ApplicationStatusUpdate,
)

router = APIRouter(prefix="/applications", tags=["applications"])

ALLOWED_STATUSES = {
    "applied",
    "screening",
    "shortlisted",
    "interview",
    "offer",
    "hired",
    "rejected",
    "withdrawn",
}


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def submit_application(
    payload: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Application:
    job = db.query(Job).filter(Job.id == payload.job_id, Job.status == "published").first()
    if not job:
        raise NotFoundError("Published job")

    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not profile:
        profile = CandidateProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()

    duplicate = (
        db.query(Application)
        .filter(Application.job_id == job.id, Application.candidate_profile_id == profile.id)
        .first()
    )
    if duplicate:
        raise ConflictError("You have already applied to this job")

    if payload.resume_id:
        resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.candidate_profile_id == profile.id).first()
        if not resume:
            raise NotFoundError("Resume")

    app_record = Application(
        organization_id=job.organization_id,
        job_id=job.id,
        candidate_profile_id=profile.id,
        resume_id=payload.resume_id,
        cover_letter=payload.cover_letter,
        status="applied",
    )
    db.add(app_record)
    db.flush()
    db.add(
        ApplicationStatusHistory(
            application_id=app_record.id,
            from_status=None,
            to_status="applied",
            changed_by_id=current_user.id,
            reason="Initial application submitted",
        )
    )
    db.commit()
    db.refresh(app_record)
    return app_record


@router.get("/mine", response_model=list[ApplicationResponse])
def list_my_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Application]:
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not profile:
        return []
    return (
        db.query(Application)
        .filter(Application.candidate_profile_id == profile.id)
        .order_by(Application.created_at.desc())
        .all()
    )


@router.patch("/{application_id}/status", response_model=ApplicationResponse)
def update_application_status(
    application_id: str,
    payload: ApplicationStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Application:
    if payload.status not in ALLOWED_STATUSES:
        raise AppError(f"Unsupported status '{payload.status}'", code="invalid_status")
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    verify_org_membership(app_record.organization_id, current_user, db)
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can change application status")

    previous = app_record.status
    app_record.status = payload.status
    now = datetime.now(timezone.utc)
    if payload.status == "shortlisted":
        app_record.shortlisted_at = now
    elif payload.status == "hired":
        app_record.hired_at = now
    elif payload.status == "rejected":
        app_record.rejection_reason = payload.reason

    db.add(
        ApplicationStatusHistory(
            application_id=app_record.id,
            from_status=previous,
            to_status=payload.status,
            changed_by_id=current_user.id,
            reason=payload.reason,
        )
    )
    db.commit()
    db.refresh(app_record)
    return app_record


@router.get("/{application_id}/history", response_model=list[ApplicationHistoryItem])
def get_application_history(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ApplicationStatusHistory]:
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    if current_user.role == "candidate":
        profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
        if not profile or app_record.candidate_profile_id != profile.id:
            raise ForbiddenError("Not authorized to view this application history")
    else:
        verify_org_membership(app_record.organization_id, current_user, db)
    return (
        db.query(ApplicationStatusHistory)
        .filter(ApplicationStatusHistory.application_id == app_record.id)
        .order_by(ApplicationStatusHistory.created_at.asc())
        .all()
    )
