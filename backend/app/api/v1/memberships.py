"""Organization membership and invitation management endpoints."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import AppError, ForbiddenError, NotFoundError
from app.core.security import generate_secure_token, hash_token
from app.db.session import get_db
from app.models import Invitation, OrganizationMembership, User
from app.schemas.organization import InvitationCreate, MembershipResponse, MembershipRoleUpdate
from app.services.audit import record_audit_event

router = APIRouter(prefix="/organizations/{org_id}", tags=["memberships"])


@router.get("/members", response_model=list[MembershipResponse])
def list_members(
    org_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OrganizationMembership]:
    verify_org_membership(org_id, current_user, db)
    return (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.organization_id == org_id, OrganizationMembership.is_active.is_(True))
        .all()
    )


@router.post("/invitations", status_code=status.HTTP_201_CREATED)
def invite_member(
    org_id: str,
    payload: InvitationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    membership = verify_org_membership(org_id, current_user, db)
    if membership.role != "admin":
        raise ForbiddenError("Only organization admins can invite members")

    normalized_email = payload.email.lower()
    now = datetime.now(timezone.utc)
    existing_inv = (
        db.query(Invitation)
        .filter(
            Invitation.organization_id == org_id,
            Invitation.email == normalized_email,
            Invitation.expires_at > now,
        )
        .first()
    )
    if existing_inv:
        raise AppError(
            "An active invitation already exists for this email",
            code="duplicate_invitation",
            status_code=409,
        )

    raw_token = generate_secure_token(32)
    invitation = Invitation(
        organization_id=org_id,
        email=normalized_email,
        role=payload.role,
        token_hash=hash_token(raw_token),
        invited_by_id=current_user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(invitation)
    db.flush()
    record_audit_event(
        db,
        action="member.invited",
        resource_type="invitation",
        resource_id=invitation.id,
        organization_id=org_id,
        actor_id=current_user.id,
        details={"role": invitation.role},
    )
    db.commit()
    return {"id": invitation.id, "email": invitation.email, "role": invitation.role, "status": "invited"}


@router.get("/invitations")
def list_invitations(
    org_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    membership = verify_org_membership(org_id, current_user, db)
    if membership.role != "admin":
        raise ForbiddenError("Only organization admins can view invitations")
    rows = (
        db.query(Invitation)
        .filter(Invitation.organization_id == org_id)
        .order_by(Invitation.expires_at.desc())
        .all()
    )
    now = datetime.now(timezone.utc)
    return [
        {
            "id": inv.id,
            "email": inv.email,
            "role": inv.role,
            "expires_at": inv.expires_at.isoformat() if inv.expires_at else None,
            "expired": (inv.expires_at.replace(tzinfo=timezone.utc) if inv.expires_at.tzinfo is None else inv.expires_at) < now
            if inv.expires_at
            else False,
        }
        for inv in rows
    ]


@router.delete("/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_invitation(
    org_id: str,
    invitation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    membership = verify_org_membership(org_id, current_user, db)
    if membership.role != "admin":
        raise ForbiddenError("Only organization admins can revoke invitations")
    inv = (
        db.query(Invitation)
        .filter(Invitation.id == invitation_id, Invitation.organization_id == org_id)
        .first()
    )
    if not inv:
        raise NotFoundError("Invitation")
    record_audit_event(
        db,
        action="member.invitation_revoked",
        resource_type="invitation",
        resource_id=inv.id,
        organization_id=org_id,
        actor_id=current_user.id,
    )
    db.delete(inv)
    db.commit()


@router.patch("/members/{member_id}", response_model=MembershipResponse)
def update_member_role(
    org_id: str,
    member_id: str,
    payload: MembershipRoleUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizationMembership:
    actor = verify_org_membership(org_id, current_user, db)
    if actor.role != "admin":
        raise ForbiddenError("Only organization admins can change member roles")
    target = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.id == member_id, OrganizationMembership.organization_id == org_id)
        .first()
    )
    if not target:
        raise NotFoundError("Membership")
    if target.user_id == current_user.id and payload.role == "admin" and target.role != "admin":
        raise ForbiddenError("You cannot elevate your own organization role")
    target.role = payload.role
    record_audit_event(
        db,
        action="member.role_updated",
        resource_type="organization_membership",
        resource_id=target.id,
        organization_id=org_id,
        actor_id=current_user.id,
        details={"new_role": target.role},
    )
    db.commit()
    db.refresh(target)
    return target


@router.post("/members/{member_id}/deactivate", response_model=MembershipResponse)
def deactivate_member(
    org_id: str,
    member_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizationMembership:
    actor = verify_org_membership(org_id, current_user, db)
    if actor.role != "admin":
        raise ForbiddenError("Only organization admins can deactivate members")
    target = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.id == member_id, OrganizationMembership.organization_id == org_id)
        .first()
    )
    if not target:
        raise NotFoundError("Membership")
    if target.user_id == current_user.id:
        raise ForbiddenError("You cannot deactivate your own membership")
    target.is_active = False
    record_audit_event(
        db,
        action="member.deactivated",
        resource_type="organization_membership",
        resource_id=target.id,
        organization_id=org_id,
        actor_id=current_user.id,
    )
    db.commit()
    db.refresh(target)
    return target


@router.post("/members/{member_id}/reactivate", response_model=MembershipResponse)
def reactivate_member(
    org_id: str,
    member_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizationMembership:
    actor = verify_org_membership(org_id, current_user, db)
    if actor.role != "admin":
        raise ForbiddenError("Only organization admins can reactivate members")
    target = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.id == member_id, OrganizationMembership.organization_id == org_id)
        .first()
    )
    if not target:
        raise NotFoundError("Membership")
    target.is_active = True
    record_audit_event(
        db,
        action="member.reactivated",
        resource_type="organization_membership",
        resource_id=target.id,
        organization_id=org_id,
        actor_id=current_user.id,
    )
    db.commit()
    db.refresh(target)
    return target
