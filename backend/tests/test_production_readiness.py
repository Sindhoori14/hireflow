"""Production readiness checks for health payload hygiene and configuration safety."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings


def test_health_endpoint_does_not_leak_secrets(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.text.lower()
    for sensitive in ("secret_key", "password", "database_url", "redis_url", "token"):
        assert sensitive not in body


def test_production_settings_reject_insecure_defaults() -> None:
    with pytest.raises(ValueError):
        Settings(
            app_env="production",
            secret_key="change-me",
            debug=False,
        )
