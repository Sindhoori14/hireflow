"""Secure HttpOnly auth cookie helpers and double-submit CSRF middleware."""

from __future__ import annotations

import secrets

from fastapi import Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import settings

CSRF_EXEMPT_PREFIXES = (
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/auth/password-reset/",
)
STATE_CHANGING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def _cookie_secure() -> bool:
    return settings.auth_cookie_secure or settings.app_env == "production"


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> str:
    """Attach HttpOnly access/refresh cookies and a readable double-submit CSRF cookie."""
    secure = _cookie_secure()
    samesite = settings.auth_cookie_samesite
    csrf_token = secrets.token_urlsafe(32)

    response.set_cookie(
        key=settings.auth_access_cookie_name,
        value=access_token,
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
    )
    response.set_cookie(
        key=settings.auth_refresh_cookie_name,
        value=refresh_token,
        max_age=settings.refresh_token_expire_days * 86400,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path=f"{settings.api_v1_prefix}/auth",
    )
    response.set_cookie(
        key=settings.auth_csrf_cookie_name,
        value=csrf_token,
        max_age=settings.refresh_token_expire_days * 86400,
        httponly=False,
        secure=secure,
        samesite=samesite,
        path="/",
    )
    return csrf_token


def clear_auth_cookies(response: Response) -> None:
    """Clear auth and CSRF cookies on logout."""
    response.delete_cookie(key=settings.auth_access_cookie_name, path="/")
    response.delete_cookie(
        key=settings.auth_refresh_cookie_name,
        path=f"{settings.api_v1_prefix}/auth",
    )
    response.delete_cookie(key=settings.auth_csrf_cookie_name, path="/")


class CSRFMiddleware(BaseHTTPMiddleware):
    """Double-submit CSRF guard for cookie-authenticated state-changing requests.

    Requests explicitly authenticated via an ``Authorization: Bearer ...`` header
    are not susceptible to browser cookie CSRF and bypass this check.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        if (
            not settings.csrf_protection_enabled
            or request.method not in STATE_CHANGING_METHODS
            or request.url.path.startswith(CSRF_EXEMPT_PREFIXES)
        ):
            return await call_next(request)

        auth_header = request.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            return await call_next(request)

        has_auth_cookie = (
            settings.auth_access_cookie_name in request.cookies
            or settings.auth_refresh_cookie_name in request.cookies
        )
        if not has_auth_cookie:
            return await call_next(request)

        cookie_csrf = request.cookies.get(settings.auth_csrf_cookie_name, "")
        header_csrf = request.headers.get("x-csrf-token", "")
        if not cookie_csrf or not header_csrf or not secrets.compare_digest(cookie_csrf, header_csrf):
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "csrf_validation_failed",
                        "message": "Missing or invalid CSRF token",
                    }
                },
            )
        return await call_next(request)
