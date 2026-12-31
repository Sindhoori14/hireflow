"""Organization management endpoints."""

import re

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles, verify_org_membership
from app.core.errors import ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import Application, AuditLog, Interview, Job, Organization, OrganizationMembership, User
from app.schemas.organization import OrganizationCreate, OrganizationResponse, OrganizationUpdate
from app.services.audit import record_audit_event

router = APIRouter(prefix="/organizations", tags=["organizations"])


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    current_user: User = Depends(require_roles("admin", "recruiter")),
    db: Session = Depends(get_db),
) -> Organization:
    base_slug = _slugify(payload.name)
    slug = base_slug
    i = 1
    while db.query(Organization).filter(Organization.slug == slug).first():
        i += 1
        slug = f"{base_slug}-{i}"
    org = Organization(
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
        website=payload.website,
        retention_days=payload.retention_days,
    )
    db.add(org)
    db.flush()
    db.add(OrganizationMembership(organization_id=org.id, user_id=current_user.id, role="admin"))
    db.commit()
    db.refresh(org)
    return org


@router.get("", response_model=list[OrganizationResponse])
def list_my_organizations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Organization]:
    return (
        db.query(Organization)
        .join(OrganizationMembership, OrganizationMembership.organization_id == Organization.id)
        .filter(
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.is_active.is_(True),
        )
        .all()
    )


@router.get("/{org_id}", response_model=OrganizationResponse)
def get_organization(
    org_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Organization:
    verify_org_membership(org_id, current_user, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise NotFoundError("Organization")
    return org


@router.patch("/{org_id}", response_model=OrganizationResponse)
def update_organization(
    org_id: str,
    payload: OrganizationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Organization:
    membership = verify_org_membership(org_id, current_user, db)
    if membership.role != "admin":
        raise ForbiddenError("Only organization admins can update settings")
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise NotFoundError("Organization")
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(org, field, value)
    if updates:
        record_audit_event(
            db,
            action="organization.updated",
            resource_type="organization",
            resource_id=org.id,
            organization_id=org.id,
            actor_id=current_user.id,
            details={"fields": sorted(updates.keys())},
        )
    db.commit()
    db.refresh(org)
    return org


@router.get("/{org_id}/overview")
def get_organization_overview(
    org_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return organization-isolated operational overview for admins and recruiters."""
    verify_org_membership(org_id, current_user, db)
    if current_user.role not in {"admin", "recruiter"}:
        raise ForbiddenError("Admin or recruiter access required")
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise NotFoundError("Organization")

    return {
        "organization_id": org.id,
        "name": org.name,
        "active_members": (
            db.query(OrganizationMembership)
            .filter(OrganizationMembership.organization_id == org_id, OrganizationMembership.is_active.is_(True))
            .count()
        ),
        "open_jobs": db.query(Job).filter(Job.organization_id == org_id, Job.status == "published").count(),
        "draft_jobs": db.query(Job).filter(Job.organization_id == org_id, Job.status == "draft").count(),
        "total_applications": db.query(Application).filter(Application.organization_id == org_id).count(),
        "scheduled_interviews": (
            db.query(Interview)
            .filter(Interview.organization_id == org_id, Interview.status == "scheduled")
            .count()
        ),
        "audit_events": db.query(AuditLog).filter(AuditLog.organization_id == org_id).count(),
    }
