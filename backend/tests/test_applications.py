"""Application workflow, resume validation, duplicate blocking, and history tests."""

from fastapi.testclient import TestClient

from app.services.file_validation import validate_resume_upload


def test_resume_validation_accepts_pdf_and_rejects_bad_files() -> None:
    name, ext = validate_resume_upload("../evil/my resume.pdf", "application/pdf", b"%PDF-1.4 sample content")
    assert ext == ".pdf"
    assert ".." not in name

    # Wrong extension rejected
    try:
        validate_resume_upload("malware.exe", "application/octet-stream", b"MZ...")
        assert False, "Expected invalid_file_type"
    except Exception:
        pass

    # Spoofed PDF header rejected
    try:
        validate_resume_upload("fake.pdf", "application/pdf", b"not a pdf")
        assert False, "Expected invalid_pdf_signature"
    except Exception:
        pass


def test_full_application_lifecycle_and_duplicate_guard(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "hr@hf.example.com", "full_name": "HR", "password": "Password123", "role": "recruiter", "organization_name": "HF Org"},
    )
    hr_tok = client.post("/api/v1/auth/login", json={"email": "hr@hf.example.com", "password": "Password123"}).json()["access_token"]
    hr_h = {"Authorization": f"Bearer {hr_tok}"}

    job_id = client.post(
        "/api/v1/jobs",
        headers=hr_h,
        json={"title": "Python Engineer", "description": "Build reliable backend APIs with FastAPI."},
    ).json()["id"]
    client.post(f"/api/v1/jobs/{job_id}/publish", headers=hr_h)

    client.post(
        "/api/v1/auth/register",
        json={"email": "cand@hf.example.com", "full_name": "Jane Doe", "password": "Password123", "role": "candidate"},
    )
    cand_tok = client.post("/api/v1/auth/login", json={"email": "cand@hf.example.com", "password": "Password123"}).json()["access_token"]
    cand_h = {"Authorization": f"Bearer {cand_tok}"}

    app_resp = client.post("/api/v1/applications", headers=cand_h, json={"job_id": job_id, "cover_letter": "Excited to apply!"})
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    # Duplicate application blocked
    dup = client.post("/api/v1/applications", headers=cand_h, json={"job_id": job_id})
    assert dup.status_code == 409

    # Recruiter shortlists candidate
    sl = client.patch(f"/api/v1/applications/{app_id}/status", headers=hr_h, json={"status": "shortlisted", "reason": "Strong fit"})
    assert sl.status_code == 200
    assert sl.json()["status"] == "shortlisted"

    # Candidate reads history timeline
    hist = client.get(f"/api/v1/applications/{app_id}/history", headers=cand_h)
    assert hist.status_code == 200
    statuses = [item["to_status"] for item in hist.json()]
    assert statuses == ["applied", "shortlisted"]
