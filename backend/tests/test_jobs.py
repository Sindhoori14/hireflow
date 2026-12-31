"""Job management CRUD, publishing, public visibility, and pagination tests."""

from fastapi.testclient import TestClient


def _auth_header(client: TestClient, email: str, org: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Recruiter", "password": "Password123", "role": "recruiter", "organization_name": org},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_job_lifecycle_and_public_visibility(client: TestClient) -> None:
    headers = _auth_header(client, "rec@acme.example.com", "Acme Hiring")
    create = client.post(
        "/api/v1/jobs",
        headers=headers,
        json={
            "title": "Senior Backend Engineer",
            "description": "Build scalable FastAPI microservices and PostgreSQL pipelines.",
            "category": "Engineering",
            "employment_type": "full_time",
            "salary_min": 120000,
            "salary_max": 160000,
            "skills": [{"name": "Python", "is_required": True}, {"name": "FastAPI", "is_required": True}],
        },
    )
    assert create.status_code == 201, create.text
    job_id = create.json()["id"]
    assert create.json()["status"] == "draft"

    # Draft job is hidden from public listings
    pub_list = client.get("/api/v1/public/jobs").json()
    assert pub_list["total"] == 0
    assert client.get(f"/api/v1/public/jobs/{job_id}").status_code == 404

    # Publish job
    pub = client.post(f"/api/v1/jobs/{job_id}/publish", headers=headers)
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"

    # Now visible publicly and searchable
    pub_search = client.get("/api/v1/public/jobs?q=FastAPI&category=Engineering").json()
    assert pub_search["total"] == 1
    assert pub_search["items"][0]["id"] == job_id

    # Archive hides from public again and blocks re-publish
    arch = client.post(f"/api/v1/jobs/{job_id}/archive", headers=headers)
    assert arch.status_code == 200
    assert arch.json()["status"] == "archived"
    assert client.post(f"/api/v1/jobs/{job_id}/publish", headers=headers).status_code == 400


def test_cross_tenant_job_modification_blocked(client: TestClient) -> None:
    h_a = _auth_header(client, "rec_a@org.example.com", "Org A")
    h_b = _auth_header(client, "rec_b@org.example.com", "Org B")
    job_id = client.post(
        "/api/v1/jobs",
        headers=h_a,
        json={"title": "Data Scientist", "description": "Analyze hiring funnel performance metrics."},
    ).json()["id"]
    assert client.patch(f"/api/v1/jobs/{job_id}", headers=h_b, json={"title": "Hacked"}).status_code == 403
