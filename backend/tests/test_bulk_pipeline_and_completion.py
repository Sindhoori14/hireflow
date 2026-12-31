"""Tests for recruiter bulk pipeline status updates and candidate profile completion."""

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_bulk_status_update_handles_mixed_outcomes_and_rbac(client: TestClient) -> None:
    rec_a = _auth(client, "bp_reca@example.com", "Rec A", "recruiter")
    rec_b = _auth(client, "bp_recb@example.com", "Rec B", "recruiter")
    c1 = _auth(client, "bp_c1@example.com", "C1", "candidate")
    c2 = _auth(client, "bp_c2@example.com", "C2", "candidate")

    org_a = client.post("/api/v1/organizations", json={"name": "Bulk Org A"}, headers=rec_a).json()
    client.post("/api/v1/organizations", json={"name": "Bulk Org B"}, headers=rec_b)
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org_a["id"],
            "title": "Cloud Architect",
            "description": "Architect resilient services.",
            "requirements": "Python AWS",
        },
        headers=rec_a,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec_a)

    a1 = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=c1).json()
    a2 = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=c2).json()

    # Candidate cannot perform bulk updates
    assert (
        client.post(
            "/api/v1/applications/bulk-status",
            json={"application_ids": [a1["id"]], "status": "shortlisted"},
            headers=c1,
        ).status_code
        == 403
    )

    # Recruiter B gets per-item forbidden
    cross = client.post(
        "/api/v1/applications/bulk-status",
        json={"application_ids": [a1["id"]], "status": "shortlisted"},
        headers=rec_b,
    )
    assert cross.status_code == 200
    assert cross.json()["updated_count"] == 0
    assert cross.json()["failed"][0]["reason"] == "forbidden"

    # Withdraw a2 so it's in terminal state
    client.post(f"/api/v1/applications/{a2['id']}/withdraw", headers=c2)

    # Recruiter A moves a1 (succeeds), a2 (fails terminal), missing (fails not_found)
    res = client.post(
        "/api/v1/applications/bulk-status",
        json={"application_ids": [a1["id"], a2["id"], "nonexistent", a1["id"]], "status": "shortlisted"},
        headers=rec_a,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["updated"] == [a1["id"]]
    assert body["failed_count"] == 2
    reasons = {item["application_id"]: item["reason"] for item in body["failed"]}
    assert reasons[a2["id"]] == "invalid_status_transition"
    assert reasons["nonexistent"] == "not_found"


def test_candidate_profile_completion_tracks_progress(client: TestClient) -> None:
    cand = _auth(client, "comp_c@example.com", "Comp User", "candidate")
    before = client.get("/api/v1/candidates/me/completion", headers=cand)
    assert before.status_code == 200
    assert before.json()["completion_percent"] == 0
    assert len(before.json()["missing_fields"]) == 6

    client.patch(
        "/api/v1/candidates/me",
        json={
            "headline": "Backend Developer",
            "summary": "FastAPI specialist",
            "location": "Remote",
            "years_experience": 3,
            "skills": ["python", "fastapi"],
        },
        headers=cand,
    )
    after = client.get("/api/v1/candidates/me/completion", headers=cand).json()
    assert after["completed_count"] == 5
    assert after["missing_fields"] == ["resume"]
    assert after["completion_percent"] == 83
