"""Recruitment pipeline endpoints: shortlist, reject, Kanban board, timeline."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import (
    Application,
    ApplicationStatusHistory,
    InternalNote,
    Interview,
    Job,
    User,
)
from app.schemas.pipeline import RejectRequest, ShortlistRequest

router = APIRouter(tags=["pipeline"])

PIPELINE_STAGES = ["applied", "screening", "shortlisted", "interview", "offer", "hired", "rejected"]


@router.post("/applications/{application_id}/shortlist")
def shortlist_application(
    application_id: str,
    payload: ShortlistRequest = ShortlistRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can shortlist candidates")
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    verify_org_membership(app_record.organization_id, current_user, db)

    prev = app_record.status
    app_record.status = "shortlisted"
    app_record.shortlisted_at = datetime.now(timezone.utc)
    db.add(
        ApplicationStatusHistory(
            application_id=app_record.id,
            from_status=prev,
            to_status="shortlisted",
            changed_by_id=current_user.id,
            reason=payload.reason,
        )
    )
    db.commit()
    return {"id": app_record.id, "status": app_record.status}


@router.post("/applications/{application_id}/reject")
def reject_application(
    application_id: str,
    payload: RejectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can reject candidates")
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    verify_org_membership(app_record.organization_id, current_user, db)

    prev = app_record.status
    app_record.status = "rejected"
    app_record.rejection_reason = payload.reason
    db.add(
        ApplicationStatusHistory(
            application_id=app_record.id,
            from_status=prev,
            to_status="rejected",
            changed_by_id=current_user.id,
            reason=payload.reason,
        )
    )
    db.commit()
    return {"id": app_record.id, "status": app_record.status, "reason": payload.reason}


@router.get("/jobs/{job_id}/pipeline")
def get_job_pipeline_board(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise NotFoundError("Job")
    if current_user.role == "candidate":
        raise ForbiddenError("Staff access required")
    verify_org_membership(job.organization_id, current_user, db)

    apps = db.query(Application).filter(Application.job_id == job.id).all()
    columns: dict[str, list[dict[str, Any]]] = {stage: [] for stage in PIPELINE_STAGES}
    for app_record in apps:
        col = app_record.status if app_record.status in columns else "applied"
        columns[col].append(
            {
                "application_id": app_record.id,
                "candidate_profile_id": app_record.candidate_profile_id,
                "status": app_record.status,
                "created_at": app_record.created_at.isoformat(),
            }
        )
    return {"job_id": job.id, "job_title": job.title, "stages": columns, "total": len(apps)}


@router.get("/applications/{application_id}/timeline")
def get_application_timeline(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    if current_user.role == "candidate":
        raise ForbiddenError("Staff access required for internal timeline")
    verify_org_membership(app_record.organization_id, current_user, db)

    events: list[dict[str, Any]] = []
    for h in db.query(ApplicationStatusHistory).filter(ApplicationStatusHistory.application_id == app_record.id).all():
        events.append({"type": "status_change", "timestamp": h.created_at.isoformat(), "summary": f"{h.from_status or 'new'} -> {h.to_status}", "details": h.reason})
    for iv in db.query(Interview).filter(Interview.application_id == app_record.id).all():
        events.append({"type": "interview", "timestamp": iv.scheduled_at.isoformat(), "summary": f"Interview: {iv.title} ({iv.interview_type})", "details": iv.status})
    for note in db.query(InternalNote).filter(InternalNote.application_id == app_record.id).all():
        events.append({"type": "note", "timestamp": note.created_at.isoformat(), "summary": "Internal note added", "details": note.content})
    events.sort(key=lambda e: e["timestamp"], reverse=True)
    return {"application_id": app_record.id, "events": events}
