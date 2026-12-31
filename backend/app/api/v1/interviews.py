"""Interview scheduling, interviewer assignment, and structured feedback endpoints."""

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import (
    Application,
    CandidateProfile,
    Interview,
    InterviewFeedback,
    InterviewerAssignment,
    OrganizationMembership,
    User,
)
from app.schemas.pipeline import (
    InterviewCreate,
    InterviewFeedbackCreate,
    InterviewFeedbackResponse,
    InterviewResponse,
    InterviewUpdate,
    InterviewerAssignRequest,
)
from app.services.application_lifecycle import transition_application_status
from app.services.audit import record_audit_event
from app.services.notification_service import create_notification_once

router = APIRouter(prefix="/interviews", tags=["interviews"])


def _verify_interviewers_in_org(org_id: str, interviewer_ids: set[str], db: Session) -> None:
    """Ensure every assigned interviewer is an active member of the organization."""
    if not interviewer_ids:
        return
    valid_ids = {
        row[0]
        for row in (
            db.query(OrganizationMembership.user_id)
            .filter(
                OrganizationMembership.organization_id == org_id,
                OrganizationMembership.user_id.in_(interviewer_ids),
                OrganizationMembership.is_active.is_(True),
            )
            .all()
        )
    }
    invalid = sorted(interviewer_ids - valid_ids)
    if invalid:
        raise ForbiddenError(
            "One or more assigned interviewers do not belong to this organization"
        )


def _normalize_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _check_interviewer_conflict(
    db: Session,
    interviewer_ids: set[str],
    scheduled_at: datetime,
    duration_minutes: int,
    *,
    exclude_interview_id: str | None = None,
) -> None:
    """Reject overlapping scheduled interviews for the same interviewer."""
    if not interviewer_ids:
        return
    new_start = _normalize_utc(scheduled_at)
    new_end = new_start + timedelta(minutes=duration_minutes)
    q = (
        db.query(Interview)
        .join(InterviewerAssignment, InterviewerAssignment.interview_id == Interview.id)
        .filter(
            InterviewerAssignment.interviewer_id.in_(interviewer_ids),
            Interview.status == "scheduled",
        )
    )
    if exclude_interview_id:
        q = q.filter(Interview.id != exclude_interview_id)
    for existing in q.all():
        ex_start = _normalize_utc(existing.scheduled_at)
        ex_end = ex_start + timedelta(minutes=existing.duration_minutes)
        if new_start < ex_end and new_end > ex_start:
            raise ConflictError("Assigned interviewer has a conflicting scheduled interview")


@router.post("", response_model=InterviewResponse, status_code=status.HTTP_201_CREATED)
def schedule_interview(
    payload: InterviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Interview:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can schedule interviews")
    app_record = db.query(Application).filter(Application.id == payload.application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    verify_org_membership(app_record.organization_id, current_user, db)

    interviewer_ids = set(payload.interviewer_ids)
    _verify_interviewers_in_org(app_record.organization_id, interviewer_ids, db)
    _check_interviewer_conflict(db, interviewer_ids, payload.scheduled_at, payload.duration_minutes)

    interview = Interview(
        organization_id=app_record.organization_id,
        application_id=app_record.id,
        title=payload.title.strip(),
        interview_type=payload.interview_type,
        scheduled_at=payload.scheduled_at,
        duration_minutes=payload.duration_minutes,
        meeting_link=payload.meeting_link,
        location=payload.location,
        status="scheduled",
    )
    db.add(interview)
    db.flush()
    for uid in interviewer_ids:
        db.add(InterviewerAssignment(interview_id=interview.id, interviewer_id=uid))
    if app_record.status in {"applied", "screening", "shortlisted"}:
        transition_application_status(
            db,
            app_record,
            "interview",
            changed_by_id=current_user.id,
            reason=f"Interview scheduled: {interview.title}",
        )
    _notify_candidate_for_interview(
        db,
        interview,
        event_type="interview_scheduled",
        title=f"Interview scheduled: {interview.title}",
        message=f"Scheduled for {interview.scheduled_at.isoformat()} ({interview.duration_minutes} mins).",
    )
    record_audit_event(
        db,
        action="interview.scheduled",
        resource_type="interview",
        resource_id=interview.id,
        organization_id=interview.organization_id,
        actor_id=current_user.id,
        details={"interview_type": interview.interview_type},
    )
    db.commit()
    db.refresh(interview)
    return interview


@router.get("/mine", response_model=list[InterviewResponse])
def list_my_interviews(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Interview]:
    if current_user.role == "candidate":
        profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
        if not profile:
            return []
        return (
            db.query(Interview)
            .join(Application, Application.id == Interview.application_id)
            .filter(Application.candidate_profile_id == profile.id)
            .order_by(Interview.scheduled_at.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )
    return (
        db.query(Interview)
        .join(InterviewerAssignment, InterviewerAssignment.interview_id == Interview.id)
        .filter(InterviewerAssignment.interviewer_id == current_user.id)
        .order_by(Interview.scheduled_at.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.patch("/{interview_id}", response_model=InterviewResponse)
def update_interview(
    interview_id: str,
    payload: InterviewUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Interview:
    """Reschedule, update metadata, or change status (e.g., cancel/complete) of an interview."""
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can update interviews")
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise NotFoundError("Interview")
    verify_org_membership(interview.organization_id, current_user, db)

    if interview.status in {"cancelled", "completed"} and payload.scheduled_at is not None:
        raise AppError(
            f"Cannot reschedule an interview with status '{interview.status}'",
            code="invalid_interview_state",
            status_code=409,
        )
    if interview.status == "cancelled" and payload.status is not None and payload.status != "cancelled":
        raise AppError(
            "Cannot transition a cancelled interview to another status",
            code="invalid_interview_state",
            status_code=409,
        )

    new_time = payload.scheduled_at or interview.scheduled_at
    new_duration = payload.duration_minutes or interview.duration_minutes
    new_status = payload.status or interview.status

    if new_status == "scheduled" and (payload.scheduled_at is not None or payload.duration_minutes is not None):
        assigned = {
            row[0]
            for row in db.query(InterviewerAssignment.interviewer_id)
            .filter(InterviewerAssignment.interview_id == interview.id)
            .all()
        }
        _check_interviewer_conflict(
            db,
            assigned,
            new_time,
            new_duration,
            exclude_interview_id=interview.id,
        )

    if payload.title is not None:
        interview.title = payload.title.strip()
    if payload.scheduled_at is not None:
        interview.scheduled_at = payload.scheduled_at
    if payload.duration_minutes is not None:
        interview.duration_minutes = payload.duration_minutes
    if payload.meeting_link is not None:
        interview.meeting_link = payload.meeting_link
    if payload.location is not None:
        interview.location = payload.location
    if payload.status is not None:
        interview.status = payload.status

    if payload.status == "cancelled":
        _notify_candidate_for_interview(
            db,
            interview,
            event_type="interview_cancelled",
            title=f"Interview cancelled: {interview.title}",
            message="Your scheduled interview has been cancelled.",
        )
        record_audit_event(
            db,
            action="interview.cancelled",
            resource_type="interview",
            resource_id=interview.id,
            organization_id=interview.organization_id,
            actor_id=current_user.id,
        )
    elif payload.status == "completed":
        record_audit_event(
            db,
            action="interview.completed",
            resource_type="interview",
            resource_id=interview.id,
            organization_id=interview.organization_id,
            actor_id=current_user.id,
        )
    elif payload.scheduled_at is not None:
        _notify_candidate_for_interview(
            db,
            interview,
            event_type="interview_rescheduled",
            title=f"Interview rescheduled: {interview.title}",
            message=f"New schedule: {interview.scheduled_at.isoformat()}.",
        )
        record_audit_event(
            db,
            action="interview.rescheduled",
            resource_type="interview",
            resource_id=interview.id,
            organization_id=interview.organization_id,
            actor_id=current_user.id,
        )

    db.commit()
    db.refresh(interview)
    return interview


def _notify_candidate_for_interview(
    db: Session,
    interview: Interview,
    *,
    event_type: str,
    title: str,
    message: str,
) -> None:
    app_record = db.query(Application).filter(Application.id == interview.application_id).first()
    if not app_record:
        return
    profile = db.query(CandidateProfile).filter(CandidateProfile.id == app_record.candidate_profile_id).first()
    if not profile:
        return
    create_notification_once(
        db,
        user_id=profile.user_id,
        organization_id=interview.organization_id,
        event_type=event_type,
        title=title,
        message=message,
    )


@router.get("/{interview_id}", response_model=InterviewResponse)
def get_interview(
    interview_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Interview:
    """Retrieve a single interview record with candidate-ownership or org-membership checks."""
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise NotFoundError("Interview")
    if current_user.role == "candidate":
        app_record = db.query(Application).filter(Application.id == interview.application_id).first()
        profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
        if not app_record or not profile or app_record.candidate_profile_id != profile.id:
            raise ForbiddenError("Not authorized to view this interview")
    else:
        verify_org_membership(interview.organization_id, current_user, db)
    return interview


@router.post("/{interview_id}/complete", response_model=InterviewResponse)
def complete_interview(
    interview_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Interview:
    """Mark a scheduled interview as completed."""
    return update_interview(
        interview_id,
        InterviewUpdate(status="completed"),
        current_user=current_user,
        db=db,
    )


@router.post("/{interview_id}/cancel", response_model=InterviewResponse)
def cancel_interview(
    interview_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Interview:
    """Cancel a scheduled interview."""
    return update_interview(
        interview_id,
        InterviewUpdate(status="cancelled"),
        current_user=current_user,
        db=db,
    )


@router.post("/{interview_id}/interviewers", status_code=status.HTTP_201_CREATED)
def assign_interviewer(
    interview_id: str,
    payload: InterviewerAssignRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can assign interviewers")
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise NotFoundError("Interview")
    verify_org_membership(interview.organization_id, current_user, db)
    _verify_interviewers_in_org(interview.organization_id, {payload.interviewer_id}, db)
    existing = (
        db.query(InterviewerAssignment)
        .filter(
            InterviewerAssignment.interview_id == interview.id,
            InterviewerAssignment.interviewer_id == payload.interviewer_id,
        )
        .first()
    )
    if existing:
        raise ConflictError("Interviewer is already assigned")
    if interview.status == "scheduled":
        _check_interviewer_conflict(
            db,
            {payload.interviewer_id},
            interview.scheduled_at,
            interview.duration_minutes,
            exclude_interview_id=interview.id,
        )
    db.add(InterviewerAssignment(interview_id=interview.id, interviewer_id=payload.interviewer_id))
    db.commit()
    return {"interview_id": interview.id, "interviewer_id": payload.interviewer_id}


@router.post("/{interview_id}/feedback", response_model=InterviewFeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_interview_feedback(
    interview_id: str,
    payload: InterviewFeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewFeedback:
    if current_user.role == "candidate":
        raise ForbiddenError("Candidates cannot submit interview feedback")
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise NotFoundError("Interview")
    verify_org_membership(interview.organization_id, current_user, db)
    if interview.status == "cancelled":
        raise AppError(
            "Cannot submit feedback for a cancelled interview",
            code="invalid_interview_state",
            status_code=409,
        )

    existing = (
        db.query(InterviewFeedback)
        .filter(
            InterviewFeedback.interview_id == interview.id,
            InterviewFeedback.interviewer_id == current_user.id,
        )
        .first()
    )
    if existing:
        raise ConflictError("You have already submitted feedback for this interview")

    fb = InterviewFeedback(
        interview_id=interview.id,
        interviewer_id=current_user.id,
        **payload.model_dump(),
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return fb


@router.get("/{interview_id}/scorecard")
def get_interview_scorecard(
    interview_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if current_user.role == "candidate":
        raise ForbiddenError("Candidates cannot view internal scorecards")
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise NotFoundError("Interview")
    verify_org_membership(interview.organization_id, current_user, db)

    rows = db.query(InterviewFeedback).filter(InterviewFeedback.interview_id == interview.id).all()
    count = len(rows)
    if count == 0:
        return {"interview_id": interview.id, "responses": 0, "averages": None, "feedback": []}
    averages = {
        "overall_rating": round(sum(r.overall_rating for r in rows) / count, 2),
        "technical_score": round(sum(r.technical_score for r in rows) / count, 2),
        "communication_score": round(sum(r.communication_score for r in rows) / count, 2),
        "problem_solving_score": round(sum(r.problem_solving_score for r in rows) / count, 2),
    }
    return {
        "interview_id": interview.id,
        "responses": count,
        "averages": averages,
        "feedback": [InterviewFeedbackResponse.model_validate(r).model_dump() for r in rows],
    }
