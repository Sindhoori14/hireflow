"""Tests for health/readiness endpoints and authenticated user profile updates."""

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.session import get_db


def test_readiness_ok_and_db_failure_503(client: TestClient) -> None:
    ok = client.get("/api/v1/ready")
    assert ok.status_code == 200
    assert ok.json()["status"] == "ready"
    assert ok.json()["checks"]["database"] == "ok"

    broken_db = MagicMock()
    broken_db.execute.side_effect = RuntimeError("db down")
    target_app = client.app
    prev = target_app.dependency_overrides.get(get_db)
    target_app.dependency_overrides[get_db] = lambda: broken_db
    try:
        fail = client.get("/api/v1/ready")
        assert fail.status_code == 503
        assert fail.json()["status"] == "not_ready"
        assert fail.json()["checks"]["database"] == "unavailable"
    finally:
        if prev is not None:
            target_app.dependency_overrides[get_db] = prev
        else:
            target_app.dependency_overrides.pop(get_db, None)


def test_readiness_reports_redis_unavailable_without_crashing(client: TestClient) -> None:
    with patch.object(settings, "rate_limit_backend", "redis"):
        with patch("redis.Redis.from_url", side_effect=ConnectionError("redis down")):
            resp = client.get("/api/v1/ready")
    assert resp.status_code == 200
    assert resp.json()["checks"]["redis"] == "unavailable"


def test_users_me_get_patch_and_consent_toggle(client: TestClient) -> None:
    assert client.get("/api/v1/users/me").status_code == 401

    client.post(
        "/api/v1/auth/register",
        json={"email": "u21@example.com", "full_name": "Initial User", "password": "Password123", "role": "candidate"},
    )
    tok = client.post("/api/v1/auth/login", json={"email": "u21@example.com", "password": "Password123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {tok}"}

    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["full_name"] == "Initial User"

    updated = client.patch(
        "/api/v1/users/me",
        json={"full_name": "  Updated User  ", "data_consent": True},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated User"

    revoked = client.patch("/api/v1/users/me", json={"data_consent": False}, headers=headers)
    assert revoked.status_code == 200
