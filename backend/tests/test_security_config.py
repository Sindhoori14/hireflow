"""Regression tests for production security config, headers, and rate-limiter pruning."""

import time
from collections import deque

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import INSECURE_DEFAULT_SECRET, Settings
from app.core.rate_limit import SlidingWindowRateLimiter


def test_production_rejects_default_or_short_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(app_env="production", debug=False, secret_key=INSECURE_DEFAULT_SECRET)

    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(app_env="production", debug=False, secret_key="too-short-secret")


def test_production_rejects_debug_and_wildcard_cors():
    strong_key = "a" * 40
    with pytest.raises(ValidationError, match="DEBUG"):
        Settings(app_env="production", debug=True, secret_key=strong_key)

    with pytest.raises(ValidationError, match="Wildcard CORS"):
        Settings(app_env="production", debug=False, secret_key=strong_key, cors_origins="*")


def test_production_accepts_hardened_settings():
    s = Settings(
        app_env="production",
        debug=False,
        secret_key="x" * 40,
        cors_origins="https://hireflow.example.com",
        jwt_algorithm="HS256",
    )
    assert s.app_env == "production"
    assert s.cors_origin_list == ["https://hireflow.example.com"]


def test_jwt_algorithm_rejects_none_or_unknown():
    with pytest.raises(ValidationError):
        Settings(jwt_algorithm="none")


def test_security_headers_include_coop_and_corp(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
    assert res.headers.get("Cross-Origin-Resource-Policy") == "same-origin"


def test_rate_limiter_prunes_stale_ip_buckets():
    limiter = SlidingWindowRateLimiter(app=None, window_seconds=60)
    now = time.monotonic()
    limiter._hits["stale:default"] = deque([now - 120.0])
    limiter._hits["fresh:default"] = deque([now - 5.0])
    limiter._prune_stale_buckets(now - 60.0)
    assert "stale:default" not in limiter._hits
    assert "fresh:default" in limiter._hits
