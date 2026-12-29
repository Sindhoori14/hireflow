"""Organization membership and invitation management endpoints."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import ForbiddenError, NotFoundError
from app.core.security import generate_secure_token, hash_token
from app.db.session import get_db
from app.models import Invitation, OrganizationMembership, User
from app.schemas.organization import InvitationCreate, MembershipResponse, MembershipRoleUpdate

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

    raw_token = generate_secure_token(32)
    invitation = Invitation(
        organization_id=org_id,
        email=payload.email.lower(),
        role=payload.role,
        token_hash=hash_token(raw_token),
        invited_by_id=current_user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(invitation)
    db.commit()
    return {"id": invitation.id, "email": invitation.email, "role": invitation.role, "status": "invited"}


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
    target.role = payload.role
    db.commit()
    db.refresh(target)
    return target
