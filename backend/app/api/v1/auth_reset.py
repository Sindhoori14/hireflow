"""Password reset request and confirmation endpoints."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.errors import UnauthorizedError
from app.core.security import generate_secure_token, hash_password, hash_token
from app.db.session import get_db
from app.models import RefreshToken, User
from app.schemas.auth import PasswordResetConfirmRequest, PasswordResetRequest

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    user = db.query(User).filter(User.email == payload.email.lower(), User.is_active.is_(True)).first()
    if user:
        raw_token = generate_secure_token(32)
        user.reset_token_hash = hash_token(raw_token)
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        db.commit()
    # Always return generic message to prevent email enumeration
    return {"message": "If an account exists for that email, a password reset link has been sent."}


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirmRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    token_hash = hash_token(payload.token)
    user = db.query(User).filter(User.reset_token_hash == token_hash, User.is_active.is_(True)).first()
    if not user or not user.reset_token_expires_at:
        raise UnauthorizedError("Invalid or expired password reset token")

    expires = user.reset_token_expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise UnauthorizedError("Invalid or expired password reset token")

    user.password_hash = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    # Revoke all existing refresh tokens on password change
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id,
        RefreshToken.revoked_at.is_(None),
    ).update({"revoked_at": datetime.now(timezone.utc)})
    db.commit()
    return {"message": "Password has been reset successfully."}
