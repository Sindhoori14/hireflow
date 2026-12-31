"""Centralized application status state machine and history recording service."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Application, ApplicationStatusHistory

ALLOWED_STATUSES: frozenset[str] = frozenset(
    {
        "applied",
        "screening",
        "shortlisted",
        "interview",
        "offer",
        "hired",
        "rejected",
        "withdrawn",
    }
)

# Terminal states cannot transition to another state.
TERMINAL_STATUSES: frozenset[str] = frozenset({"hired", "rejected", "withdrawn"})

ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "applied": frozenset({"screening", "shortlisted", "interview", "offer", "hired", "rejected", "withdrawn"}),
    "screening": frozenset({"shortlisted", "interview", "offer", "hired", "rejected", "withdrawn"}),
    "shortlisted": frozenset({"interview", "offer", "hired", "rejected", "withdrawn"}),
    "interview": frozenset({"shortlisted", "offer", "hired", "rejected", "withdrawn"}),
    "offer": frozenset({"hired", "rejected", "withdrawn"}),
    "hired": frozenset(),
    "rejected": frozenset(),
    "withdrawn": frozenset(),
}


def validate_transition(from_status: str, to_status: str) -> None:
    """Validate that moving from `from_status` to `to_status` is permitted."""
    if to_status not in ALLOWED_STATUSES:
        raise AppError(f"Unsupported status '{to_status}'", code="invalid_status", status_code=400)
    if from_status == to_status:
        return
    allowed = ALLOWED_TRANSITIONS.get(from_status, frozenset())
    if to_status not in allowed:
        raise AppError(
            f"Cannot transition application from '{from_status}' to '{to_status}'",
            code="invalid_status_transition",
            status_code=409,
        )


def transition_application_status(
    db: Session,
    app_record: Application,
    to_status: str,
    *,
    changed_by_id: str,
    reason: str | None = None,
    allow_noop: bool = True,
) -> ApplicationStatusHistory | None:
    """Apply a validated status transition and append an immutable history entry."""
    validate_transition(app_record.status, to_status)
    previous = app_record.status
    if previous == to_status and allow_noop:
        return None

    now = datetime.now(timezone.utc)
    app_record.status = to_status
    if to_status == "shortlisted":
        app_record.shortlisted_at = now
    elif to_status == "hired":
        app_record.hired_at = now
    elif to_status == "rejected":
        app_record.rejection_reason = reason

    history = ApplicationStatusHistory(
        application_id=app_record.id,
        from_status=previous,
        to_status=to_status,
        changed_by_id=changed_by_id,
        reason=reason,
    )
    db.add(history)
    return history
