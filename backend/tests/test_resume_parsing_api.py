"""Integration tests for resume parsing, manual correction, and cross-org IDOR guard."""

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


def test_resume_parsing_idor_blocked_and_manual_correction_allowed(
    client: TestClient,
    tmp_path,
    monkeypatch,
) -> None:
    monkeypatch.setattr(settings, "local_storage_path", str(tmp_path))
    owner = _auth(client, "rp_owner@example.com", "RP Owner", "candidate")
    other_cand = _auth(client, "rp_other@example.com", "RP Other", "candidate")
    rec_a = _auth(client, "rp_reca@example.com", "Rec A", "recruiter")
    rec_b = _auth(client, "rp_recb@example.com", "Rec B", "recruiter")

    up = client.post(
        "/api/v1/resumes",
        files={"file": ("cv.pdf", io.BytesIO(b"%PDF-1.7\nPython FastAPI"), "application/pdf")},
        headers=owner,
    )
    assert up.status_code == 201
    resume_id = up.json()["id"]

    # Missing resume returns 404
    assert client.post("/api/v1/resumes/nonexistent/parse", headers=owner).status_code == 404

    # Another candidate cannot parse or edit parsed resume
    assert client.post(f"/api/v1/resumes/{resume_id}/parse", headers=other_cand).status_code == 403
    assert (
        client.patch(
            f"/api/v1/resumes/{resume_id}/parsed",
            json={"extracted_skills": ["hacked"]},
            headers=other_cand,
        ).status_code
        == 403
    )

    # Unrelated recruiter (no org application link) is blocked — IDOR regression test!
    assert client.post(f"/api/v1/resumes/{resume_id}/parse", headers=rec_b).status_code == 403
    assert (
        client.patch(
            f"/api/v1/resumes/{resume_id}/parsed",
            json={"extracted_skills": ["unauthorized"]},
            headers=rec_b,
        ).status_code
        == 403
    )

    # Org A publishes job and candidate applies, granting Org A recruiter access
    org_a = client.post("/api/v1/organizations", json={"name": "RP Org A"}, headers=rec_a).json()
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org_a["id"],
            "title": "ML Engineer",
            "description": "Train models.",
            "requirements": "Python",
        },
        headers=rec_a,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec_a)
    client.post("/api/v1/applications", json={"job_id": job["id"], "resume_id": resume_id}, headers=owner)

    # Org A recruiter can correct parsed resume; Org B still blocked
    org_b = client.post("/api/v1/organizations", json={"name": "RP Org B"}, headers=rec_b).json()
    assert org_b["id"] != org_a["id"]
    assert (
        client.patch(
            f"/api/v1/resumes/{resume_id}/parsed",
            json={"extracted_skills": ["still-blocked"]},
            headers=rec_b,
        ).status_code
        == 403
    )

    patched = client.patch(
        f"/api/v1/resumes/{resume_id}/parsed",
        json={"extracted_skills": ["python", "fastapi"], "total_years_experience": 4.0},
        headers=rec_a,
    )
    assert patched.status_code == 200
    assert patched.json()["user_corrected"] is True
    assert patched.json()["extracted_skills"] == ["python", "fastapi"]
