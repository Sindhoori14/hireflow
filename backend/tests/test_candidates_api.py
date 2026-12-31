"""Integration tests for candidate profiles, skill deduplication, search, and RBAC."""

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_candidate_profile_crud_and_org_scoped_search(client: TestClient) -> None:
    rec_a = _auth(client, "rec_ca@example.com", "Rec CA", "recruiter")
    rec_b = _auth(client, "rec_cb@example.com", "Rec CB", "recruiter")
    cand = _auth(client, "cand_c@example.com", "Cand C", "candidate")

    # Profile auto-created on GET /candidates/me
    me = client.get("/api/v1/candidates/me", headers=cand)
    assert me.status_code == 200

    # Update profile with duplicate and whitespace skills
    updated = client.patch(
        "/api/v1/candidates/me",
        json={
            "headline": "50%_Python Architect",
            "summary": "Experienced in FastAPI and SQL",
            "location": "Bengaluru",
            "years_experience": 5.5,
            "skills": ["Python", " python ", "FastAPI", ""],
        },
        headers=cand,
    )
    assert updated.status_code == 200
    assert updated.json()["location"] == "Bengaluru"

    # Candidate cannot access recruiter candidate directory
    assert client.get("/api/v1/candidates", headers=cand).status_code == 403

    # Recruiter with no org gets empty list
    assert client.get("/api/v1/candidates", headers=rec_b).json() == []

    # Org A publishes job and candidate applies
    org_a = client.post("/api/v1/organizations", json={"name": "Cand Org A"}, headers=rec_a).json()
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org_a["id"],
            "title": "API Architect",
            "description": "Lead API design.",
            "requirements": "Python FastAPI",
        },
        headers=rec_a,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec_a)
    client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand)

    # Literal wildcard characters must not match unrelated records
    found = client.get("/api/v1/candidates?q=50%25_Python&location=Benga&min_years=5&skill=python", headers=rec_a)
    assert found.status_code == 200
    assert len(found.json()) == 1

    miss = client.get("/api/v1/candidates?q=50X_Python", headers=rec_a)
    assert miss.status_code == 200
    assert miss.json() == []
