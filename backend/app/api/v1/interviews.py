"""Interview scheduling, interviewer assignment, and structured feedback endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import ConflictError, ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import (
    Application,
    CandidateProfile,
    Interview,
    InterviewFeedback,
    InterviewerAssignment,
    User,
)
from app.schemas.pipeline import (
    InterviewCreate,
    InterviewFeedbackCreate,
    InterviewFeedbackResponse,
    InterviewResponse,
    InterviewerAssignRequest,
)

router = APIRouter(prefix="/interviews", tags=["interviews"])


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
    for uid in set(payload.interviewer_ids):
        db.add(InterviewerAssignment(interview_id=interview.id, interviewer_id=uid))
    if app_record.status in {"applied", "screening", "shortlisted"}:
        app_record.status = "interview"
    db.commit()
    db.refresh(interview)
    return interview


@router.get("/mine", response_model=list[InterviewResponse])
def list_my_interviews(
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
            .all()
        )
    return (
        db.query(Interview)
        .join(InterviewerAssignment, InterviewerAssignment.interview_id == Interview.id)
        .filter(InterviewerAssignment.interviewer_id == current_user.id)
        .order_by(Interview.scheduled_at.asc())
        .all()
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
