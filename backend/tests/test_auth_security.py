"""Authentication, refresh-token rotation, RBAC, and tenant-isolation tests."""

from fastapi.testclient import TestClient

from app.core.rbac import Permission, has_permission


def _register_and_login(client: TestClient, email: str, password: str, role: str = "admin", org: str | None = None):
    payload = {"email": email, "full_name": "Test User", "password": password, "role": role}
    if org:
        payload["organization_name"] = org
    r = client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 201, r.text
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return login.json()


def test_register_duplicate_email_conflict(client: TestClient) -> None:
    _register_and_login(client, "dup@example.com", "Password123", role="candidate")
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "dup@example.com", "full_name": "Dup", "password": "Password123", "role": "candidate"},
    )
    assert r.status_code == 409


def test_invalid_login_rejected(client: TestClient) -> None:
    _register_and_login(client, "alice@example.com", "StrongPass1", role="candidate")
    r = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "WrongPassword1"})
    assert r.status_code == 401


def test_refresh_token_rotation_and_reuse_detection(client: TestClient) -> None:
    data = _register_and_login(client, "rot@example.com", "StrongPass1", role="candidate")
    old_refresh = data["refresh_token"]
    client.cookies.clear()

    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert rotated.status_code == 200
    new_refresh = rotated.json()["refresh_token"]
    assert new_refresh != old_refresh

    # Reusing the old refresh token triggers family revocation
    client.cookies.clear()
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reuse.status_code == 401

    # Subsequent use of the rotated token is also revoked
    client.cookies.clear()
    revoked = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert revoked.status_code == 401


def test_tenant_isolation_between_organizations(client: TestClient) -> None:
    org_a = _register_and_login(client, "admin_a@example.com", "StrongPass1", role="admin", org="Acme Corp")
    org_b = _register_and_login(client, "admin_b@example.com", "StrongPass1", role="admin", org="Globex Inc")

    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}

    orgs_a = client.get("/api/v1/organizations", headers=headers_a).json()
    assert len(orgs_a) == 1
    org_a_id = orgs_a[0]["id"]

    # Org B admin cannot access Org A details or members
    assert client.get(f"/api/v1/organizations/{org_a_id}", headers=headers_b).status_code == 403
    assert client.get(f"/api/v1/organizations/{org_a_id}/members", headers=headers_b).status_code == 403


def test_rbac_matrix_least_privilege() -> None:
    assert has_permission("admin", Permission.AUDIT_READ)
    assert has_permission("recruiter", Permission.JOBS_CREATE)
    assert not has_permission("hiring_manager", Permission.ORG_MANAGE)
    assert not has_permission("candidate", Permission.CANDIDATES_READ)
    assert has_permission("candidate", Permission.APPLICATIONS_SELF)
