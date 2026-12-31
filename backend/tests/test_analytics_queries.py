"""Tests for GROUP BY funnel aggregation and JOIN-based analytics endpoints."""

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_funnel_groups_application_statuses_accurately(client: TestClient) -> None:
    rec_h = _auth(client, "rec_aq@example.com", "Rec AQ", "recruiter")
    c1_h = _auth(client, "c1_aq@example.com", "C1 AQ", "candidate")
    c2_h = _auth(client, "c2_aq@example.com", "C2 AQ", "candidate")

    org = client.post("/api/v1/organizations", json={"name": "Analytics Q Org"}, headers=rec_h).json()
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Data Engineer",
            "description": "Design analytics pipelines and data warehouse schemas.",
            "requirements": "Python SQL Airflow",
        },
        headers=rec_h,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec_h)

    a1 = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=c1_h).json()
    client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=c2_h)
    client.post(f"/api/v1/applications/{a1['id']}/shortlist", headers=rec_h)

    funnel = client.get("/api/v1/analytics/funnel", headers=rec_h)
    assert funnel.status_code == 200
    body = funnel.json()
    assert body["stages"]["applied"] == 1
    assert body["stages"]["shortlisted"] == 1
    assert body["total"] == 2
