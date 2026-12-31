"""Reusable FastAPI authentication and authorization dependencies."""

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.jwt import decode_access_token
from app.db.session import get_db
from app.models import OrganizationMembership, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token: str | None = None
    if credentials and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    else:
        token = request.cookies.get(settings.auth_access_cookie_name)
    if not token:
        raise UnauthorizedError("Authentication required")
    payload = decode_access_token(token)
    user = db.query(User).filter(User.id == payload["sub"], User.is_active.is_(True)).first()
    if not user:
        raise UnauthorizedError("User not found or inactive")
    return user


def get_user_org_ids(user: User, db: Session) -> list[str]:
    memberships = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == user.id, OrganizationMembership.is_active.is_(True))
        .all()
    )
    return [m.organization_id for m in memberships]


def get_primary_org_id(user: User, db: Session) -> str | None:
    org_ids = get_user_org_ids(user, db)
    return org_ids[0] if org_ids else None


def require_roles(*allowed_roles: str):
    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenError(f"Role '{current_user.role}' is not permitted for this action")
        return current_user
    return _checker


def verify_org_membership(org_id: str, user: User, db: Session) -> OrganizationMembership:
    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == org_id,
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.is_active.is_(True),
        )
        .first()
    )
    if not membership:
        raise ForbiddenError("You do not have access to this organization")
    return membership
