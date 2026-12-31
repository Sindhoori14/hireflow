"""Regression tests for HttpOnly cookie authentication, double-submit CSRF, and rotation."""

from fastapi.testclient import TestClient

from app.core.config import settings


def test_cookie_auth_csrf_refresh_and_logout_lifecycle(client: TestClient) -> None:
    email = "cookie_user@example.com"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Cookie User", "password": "Password123", "role": "candidate"},
    )

    login = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"})
    assert login.status_code == 200

    # Verify HttpOnly and SameSite attributes on auth cookies
    set_cookies = login.headers.get_list("set-cookie")
    access_header = next(c for c in set_cookies if c.startswith(f"{settings.auth_access_cookie_name}="))
    refresh_header = next(c for c in set_cookies if c.startswith(f"{settings.auth_refresh_cookie_name}="))
    csrf_header = next(c for c in set_cookies if c.startswith(f"{settings.auth_csrf_cookie_name}="))
    assert "httponly" in access_header.lower()
    assert "samesite=lax" in access_header.lower()
    assert "httponly" in refresh_header.lower()
    assert "httponly" not in csrf_header.lower()

    csrf_token = client.cookies.get(settings.auth_csrf_cookie_name)
    assert csrf_token

    # Safe GET works via HttpOnly cookie alone (no Authorization header)
    me = client.get("/api/v1/users/me")
    assert me.status_code == 200
    assert me.json()["email"] == email

    # Cookie-authenticated state-changing request WITHOUT CSRF header is rejected (403)
    blocked = client.patch("/api/v1/candidates/me", json={"location": "Austin"})
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "csrf_validation_failed"

    # With mismatched CSRF token -> still 403
    bad_csrf = client.patch(
        "/api/v1/candidates/me",
        json={"location": "Austin"},
        headers={"X-CSRF-Token": "wrong-token"},
    )
    assert bad_csrf.status_code == 403

    # With matching CSRF token -> succeeds (200)
    ok = client.patch(
        "/api/v1/candidates/me",
        json={"location": "Austin"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert ok.status_code == 200
    assert ok.json()["location"] == "Austin"

    # Cookie-based refresh rotation works with CSRF token and rotates cookies
    refreshed = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf_token})
    assert refreshed.status_code == 200
    new_csrf = client.cookies.get(settings.auth_csrf_cookie_name)
    assert new_csrf

    # Logout clears cookies and revokes refresh token
    logged_out = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": new_csrf})
    assert logged_out.status_code == 204
    assert client.get("/api/v1/users/me").status_code == 401


def test_bearer_token_clients_bypass_cookie_csrf_check(client: TestClient) -> None:
    email = "bearer_user@example.com"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Bearer User", "password": "Password123", "role": "candidate"},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    client.cookies.clear()
    res = client.patch(
        "/api/v1/candidates/me",
        json={"location": "Seattle"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert res.status_code == 200
    assert res.json()["location"] == "Seattle"
