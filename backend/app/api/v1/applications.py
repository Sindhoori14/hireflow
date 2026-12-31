"""Job application submission, lifecycle, and history endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import ConflictError, ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import Application, ApplicationStatusHistory, CandidateProfile, Job, Resume, User
from app.schemas.candidate import (
    ApplicationCreate,
    ApplicationHistoryItem,
    ApplicationResponse,
    ApplicationStatusUpdate,
)
from app.services.application_lifecycle import (
    ALLOWED_STATUSES,
    TERMINAL_STATUSES,
    transition_application_status,
)
from app.services.audit import record_audit_event
from app.services.notification_service import create_notification_once

router = APIRouter(prefix="/applications", tags=["applications"])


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
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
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
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.patch("/{application_id}/status", response_model=ApplicationResponse)
def update_application_status(
    application_id: str,
    payload: ApplicationStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Application:
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    verify_org_membership(app_record.organization_id, current_user, db)
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can change application status")

    transition_application_status(
        db,
        app_record,
        payload.status,
        changed_by_id=current_user.id,
        reason=payload.reason,
        allow_noop=False,
    )
    record_audit_event(
        db,
        action="application.status_changed",
        resource_type="application",
        resource_id=app_record.id,
        organization_id=app_record.organization_id,
        actor_id=current_user.id,
        details={"to_status": payload.status},
    )
    profile = db.query(CandidateProfile).filter(CandidateProfile.id == app_record.candidate_profile_id).first()
    if profile:
        create_notification_once(
            db,
            user_id=profile.user_id,
            organization_id=app_record.organization_id,
            event_type="application_status",
            title=f"Application updated: {payload.status}",
            message=f"Your application status is now '{payload.status}'.",
        )
    db.commit()
    db.refresh(app_record)
    return app_record


@router.post("/{application_id}/withdraw", response_model=ApplicationResponse)
def withdraw_application(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Application:
    """Allow a candidate to withdraw their own active application."""
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not profile:
        raise ForbiddenError("Candidate profile required to withdraw application")
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    if app_record.candidate_profile_id != profile.id:
        raise ForbiddenError("You can only withdraw your own application")
    if app_record.status in TERMINAL_STATUSES:
        raise ConflictError(f"Cannot withdraw an application that is already '{app_record.status}'")
    transition_application_status(
        db,
        app_record,
        "withdrawn",
        changed_by_id=current_user.id,
        reason="Candidate withdrew application",
        allow_noop=False,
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
