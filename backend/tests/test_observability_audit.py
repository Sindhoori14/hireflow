"""Tests for readiness connectivity checks and immutable audit logging with secret redaction."""

from fastapi.testclient import TestClient

from app.services.audit import record_audit_event


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_readiness_endpoint_reports_database_and_redis_checks(client: TestClient) -> None:
    res = client.get("/api/v1/ready")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ready"
    assert body["checks"]["database"] == "ok"
    assert body["checks"]["redis"] in {"ok", "not_configured", "unavailable"}


def test_audit_log_redacts_secrets_and_enforces_admin_only_access(client: TestClient, db_session) -> None:
    admin = _auth(client, "aud_adm@example.com", "Admin", "admin")
    rec = _auth(client, "aud_rec@example.com", "Rec", "recruiter")
    org = client.post("/api/v1/organizations", json={"name": "Audit Org"}, headers=admin).json()

    record_audit_event(
        db_session,
        action="security.test_event",
        resource_type="user",
        resource_id="u-1",
        organization_id=org["id"],
        details={
            "password": "super-secret-value",
            "csrf_token": "csrf-secret",
            "authorization": "Bearer xyz",
            "safe_field": "visible",
        },
    )
    db_session.commit()

    # Non-member recruiter blocked
    assert client.get(f"/api/v1/organizations/{org['id']}/audit-logs", headers=rec).status_code == 403

    # Admin reads sanitized audit log
    logs = client.get(
        f"/api/v1/organizations/{org['id']}/audit-logs?action=security.test_event",
        headers=admin,
    )
    assert logs.status_code == 200
    assert len(logs.json()) == 1
    details = logs.json()[0]["details"]
    assert details["password"] == "[REDACTED]"
    assert details["csrf_token"] == "[REDACTED]"
    assert details["authorization"] == "[REDACTED]"
    assert details["safe_field"] == "visible"
