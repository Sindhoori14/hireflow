"""Integration tests for password-reset anti-enumeration, expiration, reuse, and revocation."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.security import hash_token
from app.models import RefreshToken, User


def test_password_reset_full_lifecycle(client: TestClient, db_session) -> None:
    email = "reset_user@example.com"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Reset User", "password": "OldPassword123", "role": "candidate"},
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "OldPassword123"}).json()
    old_refresh = login["refresh_token"]

    # Non-existent and existing emails return the exact same generic message
    r_missing = client.post("/api/v1/auth/password-reset/request", json={"email": "nobody@example.com"})
    r_exists = client.post("/api/v1/auth/password-reset/request", json={"email": email})
    assert r_missing.status_code == 200
    assert r_exists.status_code == 200
    assert r_missing.json()["message"] == r_exists.json()["message"]

    # Expired token is rejected
    user = db_session.query(User).filter(User.email == email).first()
    expired_raw = "expired-reset-token-123456"
    user.reset_token_hash = hash_token(expired_raw)
    user.reset_token_expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    db_session.commit()
    assert (
        client.post(
            "/api/v1/auth/password-reset/confirm",
            json={"token": expired_raw, "new_password": "NewPassword456"},
        ).status_code
        == 401
    )

    # Valid token resets password and revokes existing refresh tokens
    valid_raw = "valid-reset-token-abcdef123"
    user.reset_token_hash = hash_token(valid_raw)
    user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    db_session.commit()
    ok = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": valid_raw, "new_password": "NewPassword456"},
    )
    assert ok.status_code == 200

    # Token reuse is rejected
    reuse = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": valid_raw, "new_password": "AnotherPassword789"},
    )
    assert reuse.status_code == 401

    # Old refresh token is revoked
    revoked = db_session.query(RefreshToken).filter(RefreshToken.token_hash == hash_token(old_refresh)).first()
    assert revoked is not None and revoked.revoked_at is not None

    # Old password fails; new password succeeds
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "OldPassword123"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "NewPassword456"}).status_code == 200
