"""Configurable recruitment automation rules and idempotent execution engine."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import AppError, ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import AutomationExecution, AutomationRule, User
from app.services.audit import record_audit_event
from app.services.notification_service import create_notification_once

router = APIRouter(prefix="/organizations/{org_id}", tags=["automations"])

ALLOWED_TRIGGERS = {
    "application_submitted",
    "application_status_changed",
    "application_pending_review",
    "interview_scheduled",
    "interview_rescheduled",
    "interview_completed",
    "interview_feedback_pending",
    "sla_breach_detected",
}

ALLOWED_ACTIONS = {
    "send_notification",
    "notify_recruiter",
    "notify_candidate",
    "create_audit_event",
    "create_reminder",
}


class AutomationRuleCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    trigger_type: str
    conditions: dict[str, Any] = Field(default_factory=dict)
    action_type: str
    action_config: dict[str, Any] = Field(default_factory=dict)
    is_enabled: bool = True


class AutomationRuleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    conditions: dict[str, Any] | None = None
    action_config: dict[str, Any] | None = None
    is_enabled: bool | None = None


class AutomationExecuteRequest(BaseModel):
    idempotency_key: str = Field(..., min_length=2, max_length=160)
    target_user_id: str | None = None
    message: str | None = Field(default=None, max_length=500)


def _serialize_rule(rule: AutomationRule) -> dict[str, Any]:
    return {
        "id": rule.id,
        "organization_id": rule.organization_id,
        "name": rule.name,
        "description": rule.description,
        "trigger_type": rule.trigger_type,
        "conditions": rule.conditions,
        "action_type": rule.action_type,
        "action_config": rule.action_config,
        "is_enabled": rule.is_enabled,
        "created_at": rule.created_at.isoformat() if rule.created_at else None,
        "updated_at": rule.updated_at.isoformat() if rule.updated_at else None,
    }


def _require_staff(org_id: str, user: User, db: Session) -> None:
    membership = verify_org_membership(org_id, user, db)
    if membership.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Only organization admins and recruiters can manage automations")


@router.get("/automations")
def list_automation_rules(
    org_id: str,
    enabled: bool | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    _require_staff(org_id, current_user, db)
    query = db.query(AutomationRule).filter(AutomationRule.organization_id == org_id)
    if enabled is not None:
        query = query.filter(AutomationRule.is_enabled.is_(enabled))
    rules = query.order_by(AutomationRule.created_at.desc()).all()
    return [_serialize_rule(r) for r in rules]


@router.post("/automations", status_code=status.HTTP_201_CREATED)
def create_automation_rule(
    org_id: str,
    payload: AutomationRuleCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _require_staff(org_id, current_user, db)
    if payload.trigger_type not in ALLOWED_TRIGGERS:
        raise AppError(f"Unsupported trigger_type: {payload.trigger_type}", code="invalid_trigger", status_code=400)
    if payload.action_type not in ALLOWED_ACTIONS:
        raise AppError(f"Unsupported action_type: {payload.action_type}", code="invalid_action", status_code=400)

    rule = AutomationRule(
        organization_id=org_id,
        created_by_id=current_user.id,
        name=payload.name.strip(),
        description=payload.description,
        trigger_type=payload.trigger_type,
        conditions=payload.conditions,
        action_type=payload.action_type,
        action_config=payload.action_config,
        is_enabled=payload.is_enabled,
    )
    db.add(rule)
    db.flush()
    record_audit_event(
        db,
        action="automation.created",
        resource_type="automation_rule",
        resource_id=rule.id,
        organization_id=org_id,
        actor_id=current_user.id,
        details={"trigger_type": rule.trigger_type, "action_type": rule.action_type},
    )
    db.commit()
    db.refresh(rule)
    return _serialize_rule(rule)


@router.patch("/automations/{rule_id}")
def update_automation_rule(
    org_id: str,
    rule_id: str,
    payload: AutomationRuleUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _require_staff(org_id, current_user, db)
    rule = (
        db.query(AutomationRule)
        .filter(AutomationRule.id == rule_id, AutomationRule.organization_id == org_id)
        .first()
    )
    if not rule:
        raise NotFoundError("Automation rule")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)
    record_audit_event(
        db,
        action="automation.updated",
        resource_type="automation_rule",
        resource_id=rule.id,
        organization_id=org_id,
        actor_id=current_user.id,
        details={"is_enabled": rule.is_enabled},
    )
    db.commit()
    db.refresh(rule)
    return _serialize_rule(rule)


@router.delete("/automations/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_automation_rule(
    org_id: str,
    rule_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    _require_staff(org_id, current_user, db)
    rule = (
        db.query(AutomationRule)
        .filter(AutomationRule.id == rule_id, AutomationRule.organization_id == org_id)
        .first()
    )
    if not rule:
        raise NotFoundError("Automation rule")
    record_audit_event(
        db,
        action="automation.deleted",
        resource_type="automation_rule",
        resource_id=rule.id,
        organization_id=org_id,
        actor_id=current_user.id,
    )
    db.delete(rule)
    db.commit()


@router.post("/automations/{rule_id}/execute")
def execute_automation_rule(
    org_id: str,
    rule_id: str,
    payload: AutomationExecuteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Idempotently execute a safe automation rule action with duplicate-trigger suppression."""
    _require_staff(org_id, current_user, db)
    rule = (
        db.query(AutomationRule)
        .filter(AutomationRule.id == rule_id, AutomationRule.organization_id == org_id)
        .first()
    )
    if not rule:
        raise NotFoundError("Automation rule")

    existing = (
        db.query(AutomationExecution)
        .filter(
            AutomationExecution.rule_id == rule.id,
            AutomationExecution.idempotency_key == payload.idempotency_key,
        )
        .first()
    )
    if existing:
        return {
            "execution_id": existing.id,
            "rule_id": rule.id,
            "status": existing.status,
            "duplicate_suppressed": True,
        }

    if not rule.is_enabled:
        skipped = AutomationExecution(
            organization_id=org_id,
            rule_id=rule.id,
            trigger_type=rule.trigger_type,
            idempotency_key=payload.idempotency_key,
            status="skipped",
            attempt_count=1,
            error_message="Rule is disabled",
        )
        db.add(skipped)
        db.commit()
        db.refresh(skipped)
        return {
            "execution_id": skipped.id,
            "rule_id": rule.id,
            "status": "skipped",
            "duplicate_suppressed": False,
        }

    recipient_id = payload.target_user_id or current_user.id
    note_message = payload.message or str(rule.action_config.get("message") or f"Automation triggered: {rule.name}")
    exec_status = "completed"
    err_msg: str | None = None
    try:
        if rule.action_type in {"send_notification", "notify_recruiter", "notify_candidate", "create_reminder"}:
            create_notification_once(
                db,
                user_id=recipient_id,
                organization_id=org_id,
                event_type=f"automation:{rule.trigger_type}",
                title=str(rule.action_config.get("title") or rule.name),
                message=note_message,
            )
        record_audit_event(
            db,
            action=f"automation.executed.{rule.action_type}",
            resource_type="automation_rule",
            resource_id=rule.id,
            organization_id=org_id,
            actor_id=current_user.id,
            details={"trigger_type": rule.trigger_type, "idempotency_key": payload.idempotency_key},
        )
    except Exception as exc:
        db.rollback()
        exec_status = "failed"
        err_msg = str(exc)

    execution = AutomationExecution(
        organization_id=org_id,
        rule_id=rule.id,
        trigger_type=rule.trigger_type,
        idempotency_key=payload.idempotency_key,
        status=exec_status,
        attempt_count=1,
        error_message=err_msg,
    )
    db.add(execution)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = (
            db.query(AutomationExecution)
            .filter(
                AutomationExecution.rule_id == rule.id,
                AutomationExecution.idempotency_key == payload.idempotency_key,
            )
            .first()
        )
        return {
            "execution_id": existing.id if existing else None,
            "rule_id": rule.id,
            "status": existing.status if existing else "completed",
            "duplicate_suppressed": True,
        }
    db.refresh(execution)
    return {
        "execution_id": execution.id,
        "rule_id": rule.id,
        "status": execution.status,
        "duplicate_suppressed": False,
    }


@router.get("/automation-executions")
def list_automation_executions(
    org_id: str,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    _require_staff(org_id, current_user, db)
    query = db.query(AutomationExecution).filter(AutomationExecution.organization_id == org_id)
    if status_filter:
        query = query.filter(AutomationExecution.status == status_filter)
    rows = query.order_by(AutomationExecution.created_at.desc()).limit(limit).all()
    return [
        {
            "id": ex.id,
            "rule_id": ex.rule_id,
            "trigger_type": ex.trigger_type,
            "idempotency_key": ex.idempotency_key,
            "status": ex.status,
            "attempt_count": ex.attempt_count,
            "error_message": ex.error_message,
            "created_at": ex.created_at.isoformat() if ex.created_at else None,
        }
        for ex in rows
    ]
