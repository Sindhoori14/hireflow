"""Integration tests for resume upload, size cap, listing, deletion, and ownership."""

import io

from fastapi.testclient import TestClient

from app.core.config import settings


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_resume_upload_list_delete_and_ownership(client: TestClient, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "local_storage_path", str(tmp_path))
    owner = _auth(client, "res_owner@example.com", "Owner", "candidate")
    other = _auth(client, "res_other@example.com", "Other", "candidate")

    # Empty list before any upload
    assert client.get("/api/v1/resumes", headers=owner).json() == []

    # Invalid PDF header rejected
    bad = client.post(
        "/api/v1/resumes",
        files={"file": ("bad.pdf", io.BytesIO(b"not-a-pdf"), "application/pdf")},
        headers=owner,
    )
    assert bad.status_code == 400

    # Valid PDF upload succeeds
    up = client.post(
        "/api/v1/resumes",
        files={"file": ("resume.pdf", io.BytesIO(b"%PDF-1.7\nhello"), "application/pdf")},
        headers=owner,
    )
    assert up.status_code == 201
    resume_id = up.json()["id"]

    listed = client.get("/api/v1/resumes", headers=owner)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    # Another user cannot delete someone else's resume
    assert client.delete(f"/api/v1/resumes/{resume_id}", headers=other).status_code == 403

    # Missing resume returns 404
    assert client.delete("/api/v1/resumes/nonexistent", headers=owner).status_code == 404

    # Owner deletes resume successfully
    assert client.delete(f"/api/v1/resumes/{resume_id}", headers=owner).status_code == 204
    assert client.get("/api/v1/resumes", headers=owner).json() == []


def test_resume_upload_rejects_oversized_file_early(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "max_upload_size_mb", 1)
    owner = _auth(client, "res_big@example.com", "Big", "candidate")
    oversized = b"%PDF-1.7\n" + (b"0" * (1024 * 1024 + 32))
    res = client.post(
        "/api/v1/resumes",
        files={"file": ("big.pdf", io.BytesIO(oversized), "application/pdf")},
        headers=owner,
    )
    assert res.status_code == 413
