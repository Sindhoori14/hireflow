"""Comprehensive tests for recruiter pipeline actions, timeline events, and org isolation."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_shortlist_reject_board_and_timeline_with_rbac(client: TestClient) -> None:
    rec = _auth(client, "p22_rec@example.com", "P22 Rec", "recruiter")
    other = _auth(client, "p22_other@example.com", "P22 Other", "recruiter")
    cand = _auth(client, "p22_cand@example.com", "P22 Cand", "candidate")

    org = client.post("/api/v1/organizations", json={"name": "Pipe22 Org"}, headers=rec).json()
    client.post("/api/v1/organizations", json={"name": "Other22 Org"}, headers=other)

    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Reliability Engineer",
            "description": "Python and PostgreSQL.",
            "requirements": "Python",
            "skills": [{"name": "python", "is_required": True}],
        },
        headers=rec,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec)
    app_id = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand).json()["id"]

    # Unauthorized candidate & missing records
    assert client.post(f"/api/v1/applications/{app_id}/shortlist", headers=cand).status_code == 403
    assert client.post("/api/v1/applications/missing/shortlist", headers=rec).status_code == 404
    assert client.post(f"/api/v1/applications/{app_id}/reject", json={"reason": "Not a match for role"}, headers=cand).status_code == 403
    assert client.post("/api/v1/applications/missing/reject", json={"reason": "Not a match for role"}, headers=rec).status_code == 404
    assert client.get("/api/v1/jobs/missing/pipeline", headers=rec).status_code == 404
    assert client.get(f"/api/v1/jobs/{job['id']}/pipeline", headers=cand).status_code == 403
    assert client.get("/api/v1/applications/missing/timeline", headers=rec).status_code == 404
    assert client.get(f"/api/v1/applications/{app_id}/timeline", headers=cand).status_code == 403

    # Shortlist valid transition
    sl = client.post(f"/api/v1/applications/{app_id}/shortlist", json={"reason": "Strong fit"}, headers=rec)
    assert sl.status_code == 200
    assert sl.json()["status"] == "shortlisted"

    # Schedule an interview + add an internal note to enrich the timeline
    when = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    client.post(
        "/api/v1/interviews",
        json={
            "application_id": app_id,
            "title": "System Design",
            "interview_type": "technical",
            "scheduled_at": when,
            "duration_minutes": 60,
        },
        headers=rec,
    )
    client.post(
        f"/api/v1/applications/{app_id}/notes",
        json={"content": "Great API design experience."},
        headers=rec,
    )

    board = client.get(f"/api/v1/jobs/{job['id']}/pipeline", headers=rec)
    assert board.status_code == 200
    assert board.json()["total"] == 1
    assert len(board.json()["stages"]["interview"]) == 1

    timeline = client.get(f"/api/v1/applications/{app_id}/timeline", headers=rec)
    assert timeline.status_code == 200
    event_types = {e["type"] for e in timeline.json()["events"]}
    assert {"status_change", "interview", "note"}.issubset(event_types)

    # Cross-org recruiter denied
    assert client.get(f"/api/v1/applications/{app_id}/timeline", headers=other).status_code == 403

    # Reject from shortlisted works and records reason
    rej = client.post(
        f"/api/v1/applications/{app_id}/reject",
        json={"reason": "Role filled"},
        headers=rec,
    )
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"
    assert rej.json()["reason"] == "Role filled"
