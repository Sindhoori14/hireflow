"""Authentication endpoints: register, login, refresh rotation, logout, password reset."""

from datetime import datetime, timedelta, timezone
import re
import uuid

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.cookies import clear_auth_cookies, set_auth_cookies
from app.core.errors import ConflictError, UnauthorizedError
from app.core.jwt import create_access_token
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


def _issue_token_pair(user: User, db: Session, family_id: str | None = None) -> tuple[str, str, RefreshToken]:
    access_token = create_access_token(user.id, user.role)
    raw_refresh = generate_secure_token(48)
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    db_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        family_id=family_id or str(uuid.uuid4()),
        expires_at=expires_at,
    )
    db.add(db_token)
    db.flush()
    return access_token, raw_refresh, db_token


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


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")

    access_token, raw_refresh, _ = _issue_token_pair(user, db)
    db.commit()
    set_auth_cookies(response, access_token, raw_refresh)
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db),
) -> TokenResponse:
    raw_input = (
        payload.refresh_token
        if payload and payload.refresh_token
        else request.cookies.get(settings.auth_refresh_cookie_name)
    )
    if not raw_input:
        raise UnauthorizedError("Invalid refresh token")
    token_hash = hash_token(raw_input)
    existing = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    if not existing:
        raise UnauthorizedError("Invalid refresh token")

    now = datetime.now(timezone.utc)
    if existing.revoked_at is not None:
        # Reuse detected: revoke entire token family
        db.query(RefreshToken).filter(
            RefreshToken.family_id == existing.family_id,
            RefreshToken.revoked_at.is_(None),
        ).update({"revoked_at": now})
        db.commit()
        clear_auth_cookies(response)
        raise UnauthorizedError("Refresh token reuse detected; session revoked")

    expires = existing.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < now:
        existing.revoked_at = now
        db.commit()
        clear_auth_cookies(response)
        raise UnauthorizedError("Refresh token has expired")

    user = db.query(User).filter(User.id == existing.user_id, User.is_active.is_(True)).first()
    if not user:
        raise UnauthorizedError("User not found or inactive")

    access_token, raw_refresh, new_db_token = _issue_token_pair(user, db, family_id=existing.family_id)
    existing.revoked_at = now
    existing.replaced_by_id = new_db_token.id
    db.commit()
    set_auth_cookies(response, access_token, raw_refresh)

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    now = datetime.now(timezone.utc)
    raw_refresh = (
        payload.refresh_token
        if payload and payload.refresh_token
        else request.cookies.get(settings.auth_refresh_cookie_name)
    )
    if raw_refresh:
        token_hash = hash_token(raw_refresh)
        db.query(RefreshToken).filter(
            RefreshToken.token_hash == token_hash,
            RefreshToken.user_id == current_user.id,
        ).update({"revoked_at": now})
    else:
        db.query(RefreshToken).filter(
            RefreshToken.user_id == current_user.id,
            RefreshToken.revoked_at.is_(None),
        ).update({"revoked_at": now})
    db.commit()
    clear_auth_cookies(response)
