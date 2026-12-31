"""Tests for resume parsing API endpoints: parse success, parser failure, and manual correction."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.errors import AppError
from app.services.parsing.pipeline import ParsedResumeData


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_parse_resume_success_failure_and_correction(client: TestClient) -> None:
    cand = _auth(client, "p23_cand@example.com", "P23 Cand", "candidate")
    other = _auth(client, "p23_other@example.com", "P23 Other", "candidate")

    up = client.post(
        "/api/v1/resumes",
        files={"file": ("resume.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")},
        headers=cand,
    )
    assert up.status_code == 201
    resume_id = up.json()["id"]

    # Unauthorized user cannot parse
    assert client.post(f"/api/v1/resumes/{resume_id}/parse", headers=other).status_code == 403

    # Manual correction before any parse creates ParsedResume with user_corrected=True
    patched = client.patch(
        f"/api/v1/resumes/{resume_id}/parsed",
        json={"extracted_skills": ["python", "sql"], "total_years_experience": 4.0},
        headers=cand,
    )
    assert patched.status_code == 200
    assert patched.json()["user_corrected"] is True
    assert patched.json()["extracted_skills"] == ["python", "sql"]

    # Successful parse overwrites parsed fields and marks completed
    fake_parsed = ParsedResumeData(
        raw_text="Jane Doe\nPython FastAPI\nB.S. CS",
        name="Jane Doe",
        email="jane@example.com",
        phone="555-0100",
        skills=["python", "fastapi"],
        education=[{"degree": "B.S. CS"}],
        experience=[{"raw": "Engineer 2021-2024", "start_year": "2021", "end_year": "2024"}],
        total_years_experience=3.0,
        confidence_score=1.0,
    )
    with patch("app.api.v1.resume_parsing.parse_resume_bytes", return_value=fake_parsed):
        ok = client.post(f"/api/v1/resumes/{resume_id}/parse", headers=cand)
    assert ok.status_code == 200
    body = ok.json()
    assert body["parse_status"] == "completed"
    assert body["extracted_skills"] == ["python", "fastapi"]
    assert body["user_corrected"] is False

    # Parser failure records parse_status="failed" and propagates controlled error
    with patch(
        "app.api.v1.resume_parsing.parse_resume_bytes",
        side_effect=AppError("Corrupted PDF", code="pdf_parse_error", status_code=422),
    ):
        fail = client.post(f"/api/v1/resumes/{resume_id}/parse", headers=cand)
    assert fail.status_code == 422

    state = client.get(f"/api/v1/resumes/{resume_id}/parsed", headers=cand)
    assert state.status_code == 200
    assert state.json()["parse_status"] == "failed"
    assert "Corrupted PDF" in (state.json()["parse_error"] or "")
