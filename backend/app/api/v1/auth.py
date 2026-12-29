"""Authentication endpoints: register, login, refresh, logout, password reset."""

from datetime import datetime, timedelta, timezone
import re

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ConflictError, NotFoundError, UnauthorizedError
from app.core.security import generate_secure_token, hash_password, hash_token, verify_password
from app.db.session import get_db
from app.models import CandidateProfile, Organization, OrganizationMembership, RefreshToken, User
from app.schemas.auth import (
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "org"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> User:
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise ConflictError("An account with this email already exists")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
        data_consent_at=datetime.now(timezone.utc) if payload.data_consent else None,
    )
    db.add(user)
    db.flush()

    if payload.role == "candidate":
        db.add(CandidateProfile(user_id=user.id))
    elif payload.organization_name:
        base_slug = _slugify(payload.organization_name)
        slug = base_slug
        counter = 1
        while db.query(Organization).filter(Organization.slug == slug).first():
            counter += 1
            slug = f"{base_slug}-{counter}"
        org = Organization(name=payload.organization_name.strip(), slug=slug)
        db.add(org)
        db.flush()
        db.add(OrganizationMembership(organization_id=org.id, user_id=user.id, role=payload.role))

    db.commit()
    db.refresh(user)
    return user
