"""Tests for interview org boundary validation, history logging, conflicts, and cancel."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    ).json()
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}, reg["id"]


def test_interview_org_boundary_conflict_history_and_cancel(client: TestClient) -> None:
    rec_a, rec_a_id = _auth(client, "rec_ia@example.com", "Rec A", "recruiter")
    _, rec_b_id = _auth(client, "rec_ib@example.com", "Rec B", "recruiter")
    cand_h, _ = _auth(client, "cand_i@example.com", "Cand I", "candidate")

    org_a = client.post("/api/v1/organizations", json={"name": "Org IA"}, headers=rec_a).json()
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org_a["id"],
            "title": "Platform Engineer",
            "description": "Own cloud platform reliability and CI pipelines.",
            "requirements": "Python Docker Kubernetes",
        },
        headers=rec_a,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec_a)
    app_data = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand_h).json()

    start = (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0)

    # Cross-org interviewer assignment must be blocked
    cross = client.post(
        "/api/v1/interviews",
        json={
            "application_id": app_data["id"],
            "title": "Tech Screen",
            "scheduled_at": start.isoformat(),
            "duration_minutes": 60,
            "interviewer_ids": [rec_b_id],
        },
        headers=rec_a,
    )
    assert cross.status_code == 403

    # Valid scheduling records status history transition -> interview
    iv = client.post(
        "/api/v1/interviews",
        json={
            "application_id": app_data["id"],
            "title": "Tech Screen",
            "scheduled_at": start.isoformat(),
            "duration_minutes": 60,
            "interviewer_ids": [rec_a_id],
        },
        headers=rec_a,
    )
    assert iv.status_code == 201
    iv_id = iv.json()["id"]

    hist = client.get(f"/api/v1/applications/{app_data['id']}/history", headers=rec_a).json()
    assert any(h["to_status"] == "interview" for h in hist)

    # Overlapping interview for same interviewer returns 409
    overlap = client.post(
        "/api/v1/interviews",
        json={
            "application_id": app_data["id"],
            "title": "Overlapping Screen",
            "scheduled_at": (start + timedelta(minutes=30)).isoformat(),
            "duration_minutes": 60,
            "interviewer_ids": [rec_a_id],
        },
        headers=rec_a,
    )
    assert overlap.status_code == 409

    # Cancel interview and confirm rescheduling a cancelled interview is blocked
    cancelled = client.post(f"/api/v1/interviews/{iv_id}/cancel", headers=rec_a)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    reschedule_cancelled = client.patch(
        f"/api/v1/interviews/{iv_id}",
        json={"scheduled_at": (start + timedelta(days=1)).isoformat()},
        headers=rec_a,
    )
    assert reschedule_cancelled.status_code == 409
