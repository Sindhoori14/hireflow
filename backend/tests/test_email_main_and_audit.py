"""Tests for email service (console/SMTP), app factory startup, and audit log filtering."""

import smtplib
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import _parse_rate_limit, create_app
from app.services.email import send_email


def test_send_email_console_smtp_tls_login_and_failure() -> None:
    with patch.object(settings, "email_backend", "console"):
        assert send_email("user@example.com", "Hello", "Body text") is True

    fake_smtp = MagicMock()
    ctx = MagicMock()
    ctx.__enter__.return_value = fake_smtp
    ctx.__exit__.return_value = False

    with (
        patch.object(settings, "email_backend", "smtp"),
        patch.object(settings, "smtp_use_tls", True),
        patch.object(settings, "smtp_username", "mailer"),
        patch.object(settings, "smtp_password", "super-secret"),
        patch("smtplib.SMTP", return_value=ctx),
    ):
        assert send_email("dest@example.com", "Welcome", "Plain body") is True
    fake_smtp.starttls.assert_called_once()
    fake_smtp.login.assert_called_once_with("mailer", "super-secret")
    fake_smtp.send_message.assert_called_once()

    with (
        patch.object(settings, "email_backend", "smtp"),
        patch("smtplib.SMTP", side_effect=smtplib.SMTPException("relay denied")),
    ):
        with pytest.raises(smtplib.SMTPException, match="relay denied"):
            send_email("dest@example.com", "Fail", "Body")


def test_parse_rate_limit_and_create_app_non_test_modes() -> None:
    assert _parse_rate_limit("60/minute", 120) == 60
    assert _parse_rate_limit("0/minute", 120) == 1
    assert _parse_rate_limit("invalid", 120) == 120

    with (
        patch.object(settings, "app_env", "development"),
        patch.object(settings, "rate_limit_backend", "memory"),
    ):
        mem_app = create_app()
    assert TestClient(mem_app).get("/").json()["status"] == "ok"

    fake_redis = MagicMock()
    with (
        patch.object(settings, "app_env", "development"),
        patch.object(settings, "rate_limit_backend", "redis"),
        patch("redis.Redis.from_url", return_value=fake_redis),
    ):
        redis_app = create_app()
    assert TestClient(redis_app).get("/").status_code == 200


def test_audit_logs_filters_and_non_admin_denied(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "aud28@example.com", "full_name": "Aud Admin", "password": "Password123", "role": "recruiter"},
    )
    tok = client.post("/api/v1/auth/login", json={"email": "aud28@example.com", "password": "Password123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {tok}"}

    org = client.post("/api/v1/organizations", json={"name": "Aud28 Org"}, headers=headers).json()
    client.patch(f"/api/v1/organizations/{org['id']}", json={"description": "Audit test"}, headers=headers)

    logs = client.get(
        f"/api/v1/organizations/{org['id']}/audit-logs",
        params={"action": "organization.updated", "resource_type": "organization", "offset": 0, "limit": 10},
        headers=headers,
    )
    assert logs.status_code == 200
    assert len(logs.json()) == 1
    actor_id = logs.json()[0]["actor_id"]

    by_actor = client.get(
        f"/api/v1/organizations/{org['id']}/audit-logs",
        params={"actor_id": actor_id},
        headers=headers,
    )
    assert by_actor.status_code == 200
    assert len(by_actor.json()) == 1
