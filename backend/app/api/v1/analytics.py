"""Recruiter dashboard, hiring funnel, time-to-hire analytics, and CSV export."""

import csv
import io
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_primary_org_id
from app.core.errors import ForbiddenError
from app.db.session import get_db
from app.models import Application, Interview, Job, MatchResult, User
from app.services.audit import record_audit_event
from app.services.notification_service import create_notification_once

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _safe_csv_cell(value: object) -> str:
    """Neutralize CSV formula injection (CWE-1236)."""
    text = "" if value is None else str(value)
    if text and text[0] in {"=", "+", "-", "@", "\t", "\r"}:
        return "'" + text
    return text


@router.get("/dashboard")
def get_recruiter_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if current_user.role not in {"admin", "recruiter", "hiring_manager"}:
        raise ForbiddenError("Staff access required")
    org_id = get_primary_org_id(current_user, db)
    if not org_id:
        return {"open_jobs": 0, "total_applications": 0, "shortlisted": 0, "scheduled_interviews": 0, "hires": 0}
    return {
        "open_jobs": db.query(Job).filter(Job.organization_id == org_id, Job.status == "published").count(),
        "total_applications": db.query(Application).filter(Application.organization_id == org_id).count(),
        "shortlisted": db.query(Application).filter(Application.organization_id == org_id, Application.status == "shortlisted").count(),
        "scheduled_interviews": db.query(Interview).filter(Interview.organization_id == org_id, Interview.status == "scheduled").count(),
        "hires": db.query(Application).filter(Application.organization_id == org_id, Application.status == "hired").count(),
    }


@router.get("/summary")
def get_analytics_summary(
    from_date: datetime | None = Query(default=None),
    to_date: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return aggregated recruitment KPIs and conversion rates with optional date-range filters."""
    if current_user.role not in {"admin", "recruiter", "hiring_manager"}:
        raise ForbiddenError("Staff access required")
    org_id = get_primary_org_id(current_user, db)
    if not org_id:
        return {
            "total_jobs": 0,
            "open_jobs": 0,
            "closed_jobs": 0,
            "total_applications": 0,
            "interviewed_applications": 0,
            "hired_applications": 0,
            "interview_conversion_rate": 0.0,
            "hiring_conversion_rate": 0.0,
        }

    job_q = db.query(Job).filter(Job.organization_id == org_id)
    app_q = db.query(Application).filter(Application.organization_id == org_id)
    if from_date is not None:
        if from_date.tzinfo is None:
            from_date = from_date.replace(tzinfo=timezone.utc)
        app_q = app_q.filter(Application.created_at >= from_date)
    if to_date is not None:
        if to_date.tzinfo is None:
            to_date = to_date.replace(tzinfo=timezone.utc)
        app_q = app_q.filter(Application.created_at <= to_date)

    total_jobs = job_q.count()
    open_jobs = job_q.filter(Job.status == "published").count()
    closed_jobs = job_q.filter(Job.status == "closed").count()

    total_apps = app_q.count()
    interviewed = app_q.filter(Application.status.in_(["interview", "offer", "hired"])).count()
    hired = app_q.filter(Application.status == "hired").count()
    return {
        "total_jobs": total_jobs,
        "open_jobs": open_jobs,
        "closed_jobs": closed_jobs,
        "total_applications": total_apps,
        "interviewed_applications": interviewed,
        "hired_applications": hired,
        "interview_conversion_rate": round((interviewed / total_apps) * 100, 1) if total_apps else 0.0,
        "hiring_conversion_rate": round((hired / total_apps) * 100, 1) if total_apps else 0.0,
    }


@router.get("/funnel")
def get_hiring_funnel(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if current_user.role not in {"admin", "recruiter", "hiring_manager"}:
        raise ForbiddenError("Staff access required")
    org_id = get_primary_org_id(current_user, db)
    stages = ["applied", "screening", "shortlisted", "interview", "offer", "hired", "rejected"]
    if not org_id:
        return {"stages": {s: 0 for s in stages}}
    rows = (
        db.query(Application.status, func.count(Application.id))
        .filter(Application.organization_id == org_id, Application.status.in_(stages))
        .group_by(Application.status)
        .all()
    )
    grouped = {status_key: int(count) for status_key, count in rows}
    counts = {s: grouped.get(s, 0) for s in stages}
    return {"stages": counts, "total": sum(counts.values())}


@router.get("/time-to-hire")
def get_time_to_hire_metrics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if current_user.role not in {"admin", "recruiter", "hiring_manager"}:
        raise ForbiddenError("Staff access required")
    org_id = get_primary_org_id(current_user, db)
    if not org_id:
        return {"average_days": None, "hired_count": 0}
    hired = (
        db.query(Application)
        .filter(Application.organization_id == org_id, Application.status == "hired", Application.hired_at.isnot(None))
        .all()
    )
    if not hired:
        return {"average_days": None, "hired_count": 0}
    deltas = [(a.hired_at - a.created_at).total_seconds() / 86400.0 for a in hired if a.hired_at]
    return {"average_days": round(sum(deltas) / len(deltas), 1), "hired_count": len(deltas)}


@router.get("/export/applications.csv")
def export_applications_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can export CSV reports")
    org_id = get_primary_org_id(current_user, db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["application_id", "job_id", "candidate_profile_id", "status", "match_score", "created_at"])
    if org_id:
        rows = (
            db.query(Application, MatchResult.overall_score)
            .outerjoin(MatchResult, MatchResult.application_id == Application.id)
            .filter(Application.organization_id == org_id)
            .order_by(Application.created_at.desc())
            .all()
        )
        for a, score in rows:
            writer.writerow([
                _safe_csv_cell(a.id),
                _safe_csv_cell(a.job_id),
                _safe_csv_cell(a.candidate_profile_id),
                _safe_csv_cell(a.status),
                _safe_csv_cell(score if score is not None else ""),
                _safe_csv_cell(a.created_at.isoformat()),
            ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="hireflow_applications.csv"'},
    )


@router.get("/sla")
def get_sla_report(
    review_sla_hours: int = Query(default=48, ge=1, le=720),
    stage_sla_hours: int = Query(default=120, ge=1, le=1440),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Compute real timestamp-based recruitment SLA metrics and overdue active applications."""
    if current_user.role not in {"admin", "recruiter", "hiring_manager"}:
        raise ForbiddenError("Staff access required")
    org_id = get_primary_org_id(current_user, db)
    if not org_id:
        return {
            "review_sla_hours": review_sla_hours,
            "stage_sla_hours": stage_sla_hours,
            "overdue_count": 0,
            "average_days_in_active_pipeline": None,
            "stage_overdue_counts": {},
            "overdue_applications": [],
        }

    now = datetime.now(timezone.utc)
    active_stages = ["applied", "screening", "shortlisted", "interview", "offer"]
    apps = (
        db.query(Application)
        .filter(Application.organization_id == org_id, Application.status.in_(active_stages))
        .all()
    )
    overdue_items: list[dict[str, Any]] = []
    stage_overdue_counts: dict[str, int] = {}
    dwell_days: list[float] = []

    for app_record in apps:
        anchor = app_record.updated_at or app_record.created_at
        if anchor.tzinfo is None:
            anchor = anchor.replace(tzinfo=timezone.utc)
        hours_elapsed = max(0.0, (now - anchor).total_seconds() / 3600.0)
        dwell_days.append(hours_elapsed / 24.0)
        threshold = review_sla_hours if app_record.status == "applied" else stage_sla_hours
        if hours_elapsed > threshold:
            stage_overdue_counts[app_record.status] = stage_overdue_counts.get(app_record.status, 0) + 1
            overdue_items.append(
                {
                    "application_id": app_record.id,
                    "job_id": app_record.job_id,
                    "status": app_record.status,
                    "hours_in_stage": round(hours_elapsed, 1),
                    "sla_threshold_hours": threshold,
                }
            )

    overdue_items.sort(key=lambda x: x["hours_in_stage"], reverse=True)
    avg_days = round(sum(dwell_days) / len(dwell_days), 1) if dwell_days else None
    return {
        "review_sla_hours": review_sla_hours,
        "stage_sla_hours": stage_sla_hours,
        "overdue_count": len(overdue_items),
        "average_days_in_active_pipeline": avg_days,
        "stage_overdue_counts": stage_overdue_counts,
        "overdue_applications": overdue_items[:50],
    }


@router.post("/sla/notify-breaches")
def notify_sla_breaches(
    review_sla_hours: int = Query(default=48, ge=1, le=720),
    stage_sla_hours: int = Query(default=120, ge=1, le=1440),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Emit deduplicated SLA breach notifications for the caller when active applications are overdue."""
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can trigger SLA alerts")
    org_id = get_primary_org_id(current_user, db)
    if not org_id:
        return {"overdue_count": 0, "notifications_sent": 0}

    report = get_sla_report(
        review_sla_hours=review_sla_hours,
        stage_sla_hours=stage_sla_hours,
        current_user=current_user,
        db=db,
    )
    sent = 0
    for item in report["overdue_applications"]:
        create_notification_once(
            db,
            user_id=current_user.id,
            organization_id=org_id,
            event_type="sla_breach",
            title=f"SLA breach: application in {item['status']}",
            message=(
                f"Application {item['application_id']} has waited "
                f"{item['hours_in_stage']}h (threshold {item['sla_threshold_hours']}h)."
            ),
        )
        sent += 1
    if sent > 0:
        record_audit_event(
            db,
            action="sla.notify_breaches",
            resource_type="organization",
            resource_id=org_id,
            actor_id=current_user.id,
            organization_id=org_id,
            details={"overdue_count": report["overdue_count"]},
        )
        db.commit()
    return {"overdue_count": report["overdue_count"], "notifications_sent": sent}


@router.get("/export/interviews.csv")
def export_interviews_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Export organization-isolated interview schedule report with formula-injection neutralization."""
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only admins and recruiters can export CSV reports")
    org_id = get_primary_org_id(current_user, db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["interview_id", "application_id", "interview_type", "status", "scheduled_at", "duration_minutes"])
    if org_id:
        rows = (
            db.query(Interview)
            .filter(Interview.organization_id == org_id)
            .order_by(Interview.scheduled_at.desc())
            .all()
        )
        for iv in rows:
            writer.writerow([
                _safe_csv_cell(iv.id),
                _safe_csv_cell(iv.application_id),
                _safe_csv_cell(iv.interview_type),
                _safe_csv_cell(iv.status),
                _safe_csv_cell(iv.scheduled_at.isoformat() if iv.scheduled_at else ""),
                _safe_csv_cell(iv.duration_minutes),
            ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="hireflow_interviews.csv"'},
    )
