"""Integration tests for candidate matching endpoints, RBAC, and cross-tenant guards."""

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_matching_lifecycle_rbac_and_cross_org_isolation(client: TestClient) -> None:
    rec_a = _auth(client, "rec_ma@example.com", "Rec MA", "recruiter")
    rec_b = _auth(client, "rec_mb@example.com", "Rec MB", "recruiter")
    cand = _auth(client, "cand_m@example.com", "Cand M", "candidate")

    org_a = client.post("/api/v1/organizations", json={"name": "Match Org A"}, headers=rec_a).json()
    client.post("/api/v1/organizations", json={"name": "Match Org B"}, headers=rec_b)

    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org_a["id"],
            "title": "Python Backend Engineer",
            "description": "Build FastAPI services with PostgreSQL and Docker.",
            "requirements": "Python FastAPI PostgreSQL",
            "min_years_experience": 2,
            "required_skills": ["python", "fastapi", "postgresql"],
            "preferred_skills": ["docker"],
        },
        headers=rec_a,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec_a)

    client.patch(
        "/api/v1/candidates/me",
        json={
            "headline": "Python Backend Developer",
            "summary": "FastAPI PostgreSQL Docker APIs",
            "years_experience": 4,
            "skills": ["python", "fastapi", "postgresql", "docker"],
            "projects": [{"name": "ATS Platform"}],
        },
        headers=cand,
    )
    app_data = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand).json()

    # Candidate cannot trigger matching endpoint
    forbidden_cand = client.post(f"/api/v1/applications/{app_data['id']}/match", headers=cand)
    assert forbidden_cand.status_code == 403

    # Recruiter from another org cannot run match or view ranking
    forbidden_org = client.post(f"/api/v1/applications/{app_data['id']}/match", headers=rec_b)
    assert forbidden_org.status_code == 403
    forbidden_rank = client.get(f"/api/v1/jobs/{job['id']}/ranked-candidates", headers=rec_b)
    assert forbidden_rank.status_code == 403

    # Missing application returns 404
    missing = client.post("/api/v1/applications/does-not-exist/match", headers=rec_a)
    assert missing.status_code == 404

    # Authorized recruiter runs match and retrieves ranked candidates
    res = client.post(f"/api/v1/applications/{app_data['id']}/match", headers=rec_a)
    assert res.status_code == 200
    body = res.json()
    assert 0.0 <= body["overall_score"] <= 100.0
    assert "python" in body["matched_required_skills"]
    assert "explanation" in body

    ranking = client.get(f"/api/v1/jobs/{job['id']}/ranked-candidates", headers=rec_a)
    assert ranking.status_code == 200
    assert len(ranking.json()) == 1
    assert ranking.json()[0]["application_id"] == app_data["id"]
