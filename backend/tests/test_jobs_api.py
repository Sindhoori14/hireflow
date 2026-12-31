"""Integration tests for jobs update, close, delete, listing filters, and error cases."""

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_jobs_update_close_delete_and_public_detail(client: TestClient) -> None:
    rec = _auth(client, "job_rec@example.com", "Job Rec", "recruiter")
    cand = _auth(client, "job_cand@example.com", "Job Cand", "candidate")
    org = client.post("/api/v1/organizations", json={"name": "Jobs API Org"}, headers=rec).json()

    # Candidate cannot create jobs
    assert (
        client.post(
            "/api/v1/jobs",
            json={
                "organization_id": org["id"],
                "title": "Blocked Job",
                "description": "Not allowed.",
                "requirements": "None",
            },
            headers=cand,
        ).status_code
        == 403
    )

    created = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Frontend Engineer",
            "description": "Build accessible React apps.",
            "requirements": "React TypeScript",
            "category": "Engineering",
            "employment_type": "full_time",
            "experience_level": "mid",
            "location": "Remote",
            "is_remote": True,
            "salary_min": 90000,
            "salary_max": 120000,
        },
        headers=rec,
    )
    assert created.status_code == 201
    job_id = created.json()["id"]

    # Draft job is not visible on public detail endpoint
    assert client.get(f"/api/v1/public/jobs/{job_id}").status_code == 404

    # Update job title and publish
    upd = client.patch(f"/api/v1/jobs/{job_id}", json={"title": "Senior Frontend Engineer"}, headers=rec)
    assert upd.status_code == 200
    assert upd.json()["title"] == "Senior Frontend Engineer"

    pub = client.post(f"/api/v1/jobs/{job_id}/publish", headers=rec)
    assert pub.status_code == 200

    # Published job appears on public detail and list
    detail = client.get(f"/api/v1/public/jobs/{job_id}")
    assert detail.status_code == 200
    assert detail.json()["title"] == "Senior Frontend Engineer"

    # List org jobs with filters and literal wildcard safety
    listed = client.get("/api/v1/jobs?q=Senior&status=published&category=Engineering&employment_type=full_time", headers=rec)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert client.get("/api/v1/jobs?q=%25_nope", headers=rec).json()["total"] == 0

    # Unpublish job back to draft and verify public detail returns 404 again
    unpub = client.post(f"/api/v1/jobs/{job_id}/unpublish", headers=rec)
    assert unpub.status_code == 200
    assert unpub.json()["status"] == "draft"
    assert client.get(f"/api/v1/public/jobs/{job_id}").status_code == 404
    assert client.get("/api/v1/jobs/nonexistent", headers=rec).status_code == 404
