"""Security hardening tests covering headers, upload safety, audit logs, and data deletion."""

from fastapi.testclient import TestClient

from app.services.upload_security import has_safe_filename, is_suspicious_archive


def test_security_headers_present(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"


def test_upload_security_helpers() -> None:
    assert has_safe_filename("resume_2026.pdf") is True
    assert has_safe_filename("../secret.pdf") is False
    assert has_safe_filename("bad\x00file.pdf") is False
    assert is_suspicious_archive(b"PK...vbaProject.bin...") is True
    assert is_suspicious_archive(b"PK...word/document.xml...") is False


def test_privacy_export_and_account_deletion(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "gdpr@hf.example.com", "full_name": "GDPR User", "password": "Password123", "role": "candidate"},
    )
    login = client.post("/api/v1/auth/login", json={"email": "gdpr@hf.example.com", "password": "Password123"}).json()
    h = {"Authorization": f"Bearer {login['access_token']}"}

    export = client.get("/api/v1/privacy/my-data", headers=h)
    assert export.status_code == 200
    assert export.json()["user"]["email"] == "gdpr@hf.example.com"

    deleted = client.delete("/api/v1/privacy/my-account", headers=h)
    assert deleted.status_code == 200

    # Refresh token revoked after deletion
    client.cookies.clear()
    refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert refresh.status_code == 401
