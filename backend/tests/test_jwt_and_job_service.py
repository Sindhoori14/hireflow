"""Unit tests for JWT access-token encoding/validation and job search wildcard escaping."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from app.core.errors import UnauthorizedError
from app.core.jwt import create_access_token, decode_access_token
from app.services.job_service import _escape_like


def test_jwt_create_decode_extra_claims_and_errors() -> None:
    token = create_access_token("user-42", "recruiter", extra_claims={"org_id": "org-7"})
    payload = decode_access_token(token)
    assert payload["sub"] == "user-42"
    assert payload["role"] == "recruiter"
    assert payload["org_id"] == "org-7"

    with pytest.raises(UnauthorizedError):
        decode_access_token("not-a-jwt")

    expired = jwt.encode(
        {
            "sub": "user-42",
            "type": "access",
            "exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp()),
        },
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(UnauthorizedError):
        decode_access_token(expired)

    wrong_type = jwt.encode(
        {
            "sub": "user-42",
            "type": "refresh",
            "exp": int((datetime.now(timezone.utc) + timedelta(minutes=5)).timestamp()),
        },
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(UnauthorizedError):
        decode_access_token(wrong_type)


def test_escape_like_neutralizes_sql_wildcards() -> None:
    assert _escape_like("100%_match\\test") == r"100\%\_match\\test"
    assert _escape_like("python") == "python"
