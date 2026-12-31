"""Tests for database-aggregated analytics summary and conversion rates."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_analytics_summary_conversion_rates_and_date_filters(client: TestClient) -> None:
    rec = _auth(client, "as_rec@example.com", "AS Rec", "recruiter")
    c1 = _auth(client, "as_c1@example.com", "C1", "candidate")
    c2 = _auth(client, "as_c2@example.com", "C2", "candidate")

    # Candidate blocked
    assert client.get("/api/v1/analytics/summary", headers=c1).status_code == 403

    org = client.post("/api/v1/organizations", json={"name": "Summary Org"}, headers=rec).json()
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Analytics Engineer",
            "description": "Build SQL models.",
            "requirements": "SQL Python",
        },
        headers=rec,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec)

    a1 = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=c1).json()
    client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=c2)
    client.patch(f"/api/v1/applications/{a1['id']}/status", json={"status": "hired"}, headers=rec)

    summary = client.get("/api/v1/analytics/summary", headers=rec)
    assert summary.status_code == 200
    body = summary.json()
    assert body["total_jobs"] == 1
    assert body["open_jobs"] == 1
    assert body["total_applications"] == 2
    assert body["hired_applications"] == 1
    assert body["interview_conversion_rate"] == 50.0
    assert body["hiring_conversion_rate"] == 50.0

    # Future date window excludes current applications
    future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    empty = client.get("/api/v1/analytics/summary", params={"from_date": future}, headers=rec).json()
    assert empty["total_applications"] == 0
    assert empty["hiring_conversion_rate"] == 0.0
