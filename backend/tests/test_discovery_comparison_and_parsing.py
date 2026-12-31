"""Tests for recruiter candidate discovery, comparison, org isolation, and resume parsing."""

import pytest
from fastapi.testclient import TestClient

from app.core.errors import AppError
from app.services.parsing.docx_extractor import extract_text_from_docx
from app.services.parsing.pdf_extractor import extract_text_from_pdf
from app.services.parsing.pipeline import parse_resume_text


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_discover_and_compare_candidates_with_org_isolation(client: TestClient) -> None:
    rec1 = _auth(client, "p11_rec1@example.com", "Rec One", "recruiter")
    rec2 = _auth(client, "p11_rec2@example.com", "Rec Two", "recruiter")
    c1 = _auth(client, "p11_c1@example.com", "Cand One", "candidate")
    c2 = _auth(client, "p11_c2@example.com", "Cand Two", "candidate")

    org1 = client.post("/api/v1/organizations", json={"name": "Org Alpha"}, headers=rec1).json()
    client.post("/api/v1/organizations", json={"name": "Org Beta"}, headers=rec2)

    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org1["id"],
            "title": "Senior Python Developer",
            "description": "Build FastAPI services with PostgreSQL.",
            "requirements": "Python FastAPI PostgreSQL",
            "skills": [
                {"name": "python", "is_required": True},
                {"name": "fastapi", "is_required": True},
                {"name": "postgresql", "is_required": True},
                {"name": "docker", "is_required": False},
            ],
            "min_years_experience": 3,
        },
        headers=rec1,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec1)

    client.patch(
        "/api/v1/candidates/me",
        json={
            "headline": "Backend Python Engineer",
            "summary": "FastAPI and PostgreSQL expert",
            "years_experience": 5,
            "skills": ["python", "fastapi", "postgresql", "docker"],
            "projects": [{"name": "Python API Gateway"}],
        },
        headers=c1,
    )
    client.patch(
        "/api/v1/candidates/me",
        json={
            "headline": "Junior Web Developer",
            "summary": "HTML and Python basics",
            "years_experience": 1,
            "skills": ["python"],
        },
        headers=c2,
    )

    app1 = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=c1).json()
    app2 = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=c2).json()

    # Discovery ranks strong candidate first and exposes fairness notice
    disc = client.get(f"/api/v1/jobs/{job['id']}/discover-candidates", headers=rec1)
    assert disc.status_code == 200
    body = disc.json()
    assert body["total"] == 2
    assert body["items"][0]["application_id"] == app1["id"]
    assert body["items"][0]["overall_score"] > body["items"][1]["overall_score"]
    assert "fairness_notice" in body

    # Skill and experience filters narrow results
    filtered = client.get(
        f"/api/v1/jobs/{job['id']}/discover-candidates",
        params={"skill": "fastapi", "min_years": 3},
        headers=rec1,
    ).json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["application_id"] == app1["id"]

    # Sort by experience
    by_exp = client.get(
        f"/api/v1/jobs/{job['id']}/discover-candidates",
        params={"sort_by": "experience"},
        headers=rec1,
    ).json()
    assert by_exp["items"][0]["years_experience"] == 5.0

    # Side-by-side comparison returns both candidates
    comp = client.post(
        f"/api/v1/jobs/{job['id']}/compare-candidates",
        json={"application_ids": [app1["id"], app2["id"]]},
        headers=rec1,
    )
    assert comp.status_code == 200
    c_items = comp.json()["candidates"]
    assert len(c_items) == 2
    assert c_items[0]["application_id"] == app1["id"]
    assert c_items[0]["relevant_projects"] == ["Python API Gateway"]

    # Duplicate single ID fails with 400
    dup = client.post(
        f"/api/v1/jobs/{job['id']}/compare-candidates",
        json={"application_ids": [app1["id"], app1["id"]]},
        headers=rec1,
    )
    assert dup.status_code == 400

    # Cross-org recruiter and candidate are strictly forbidden
    assert client.get(f"/api/v1/jobs/{job['id']}/discover-candidates", headers=rec2).status_code == 403
    assert client.get(f"/api/v1/jobs/{job['id']}/discover-candidates", headers=c1).status_code == 403
    assert (
        client.post(
            f"/api/v1/jobs/{job['id']}/compare-candidates",
            json={"application_ids": [app1["id"], app2["id"]]},
            headers=rec2,
        ).status_code
        == 403
    )


def test_resume_parsing_pipeline_and_invalid_documents() -> None:
    empty = parse_resume_text("   \n  ")
    assert empty.raw_text == ""
    assert empty.warnings

    sample = (
        "Jane Doe\njane@example.com\n"
        "Skills\nPython, FastAPI, PostgreSQL\n"
        "Projects\n- Distributed Task Queue\n- Resume Matcher API\n"
        "Education\nB.S. Computer Science\n"
    )
    parsed = parse_resume_text(sample)
    assert "Distributed Task Queue" in parsed.projects
    assert "python" in parsed.skills

    with pytest.raises(AppError) as pdf_err:
        extract_text_from_pdf(b"not a pdf")
    assert pdf_err.value.code == "invalid_pdf"

    with pytest.raises(AppError) as docx_err:
        extract_text_from_docx(b"not a docx")
    assert docx_err.value.code == "invalid_docx"


def test_get_parsed_resume_authorization_and_pending_state(client: TestClient) -> None:
    cand = _auth(client, "p11_rc@example.com", "Resume Cand", "candidate")
    other = _auth(client, "p11_other@example.com", "Other Cand", "candidate")

    upload = client.post(
        "/api/v1/resumes",
        files={"file": ("cv.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")},
        headers=cand,
    )
    assert upload.status_code == 201
    resume_id = upload.json()["id"]

    res = client.get(f"/api/v1/resumes/{resume_id}/parsed", headers=cand)
    assert res.status_code == 200
    assert res.json()["parse_status"] == "pending"

    assert client.get(f"/api/v1/resumes/{resume_id}/parsed", headers=other).status_code == 403
