"""Unit tests for SQLAlchemy session lifecycle and SlidingWindowRateLimiter middleware."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.rate_limit import SlidingWindowRateLimiter
from app.db import session as db_session_mod


def test_make_engine_enables_sqlite_foreign_keys() -> None:
    eng = db_session_mod._make_engine("sqlite:///:memory:")
    try:
        with eng.connect() as conn:
            val = conn.execute(text("PRAGMA foreign_keys")).scalar()
        assert val == 1
    finally:
        eng.dispose()


def test_get_db_commits_yield_closes_and_rolls_back_on_error() -> None:
    fake_db = MagicMock()
    with patch.object(db_session_mod, "SessionLocal", return_value=fake_db):
        gen = db_session_mod.get_db()
        yielded = next(gen)
        assert yielded is fake_db
        with pytest.raises(StopIteration):
            next(gen)
        fake_db.close.assert_called_once()
        fake_db.rollback.assert_not_called()

    fake_db_err = MagicMock()
    with patch.object(db_session_mod, "SessionLocal", return_value=fake_db_err):
        gen = db_session_mod.get_db()
        next(gen)
        with pytest.raises(RuntimeError, match="boom"):
            gen.throw(RuntimeError("boom"))
        fake_db_err.rollback.assert_called_once()
        fake_db_err.close.assert_called_once()


def test_rate_limiter_middleware_enforces_limits_and_retry_after() -> None:
    mini = FastAPI()
    mini.add_middleware(
        SlidingWindowRateLimiter,
        default_limit=2,
        auth_limit=1,
        window_seconds=60,
        max_tracked_buckets=1,
    )

    @mini.get("/items")
    def items() -> dict[str, bool]:
        return {"ok": True}

    @mini.post("/api/v1/auth/login")
    def login() -> dict[str, bool]:
        return {"ok": True}

    client = TestClient(mini)
    assert client.get("/items").status_code == 200
    assert client.get("/items").status_code == 200
    limited = client.get("/items")
    assert limited.status_code == 429
    assert limited.headers.get("Retry-After") == "60"

    assert client.post("/api/v1/auth/login").status_code == 200
    assert client.post("/api/v1/auth/login").status_code == 429
