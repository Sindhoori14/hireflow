"""Read-only organization audit log endpoints (admin-only)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import ForbiddenError
from app.db.session import get_db
from app.models import AuditLog, User

router = APIRouter(prefix="/organizations/{org_id}/audit-logs", tags=["audit-logs"])


@router.get("")
def list_audit_logs(
    org_id: str,
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    actor_id: str | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    membership = verify_org_membership(org_id, current_user, db)
    if membership.role != "admin":
        raise ForbiddenError("Only organization admins can access audit logs")
    q = db.query(AuditLog).filter(AuditLog.organization_id == org_id)
    if action:
        q = q.filter(AuditLog.action == action)
    if resource_type:
        q = q.filter(AuditLog.resource_type == resource_type)
    if actor_id:
        q = q.filter(AuditLog.actor_id == actor_id)
    rows = q.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
    return [
        {
            "id": r.id,
            "action": r.action,
            "actor_id": r.actor_id,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "details": r.details,
            "request_id": r.request_id,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
