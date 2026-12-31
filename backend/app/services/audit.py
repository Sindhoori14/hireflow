"""Immutable audit logging service."""

from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import request_id_ctx
from app.models import AuditLog

REDACTED_KEYS = {
    "password",
    "password_hash",
    "token",
    "refresh_token",
    "access_token",
    "secret",
    "csrf_token",
    "authorization",
    "api_key",
    "cookie",
}


def _sanitize_details(details: dict[str, Any] | None) -> dict[str, Any]:
    if not details:
        return {}
    return {
        k: ("[REDACTED]" if k.lower() in REDACTED_KEYS else v)
        for k, v in details.items()
    }


def record_audit_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    organization_id: str | None = None,
    actor_id: str | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        organization_id=organization_id,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=_sanitize_details(details),
        ip_address=ip_address,
        request_id=request_id_ctx.get(),
    )
    db.add(entry)
    return entry
