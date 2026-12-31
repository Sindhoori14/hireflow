"""Full interview lifecycle, notification, audit, and feedback authorization tests."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    ).json()
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}, reg["id"]


def test_complete_interview_lifecycle_feedback_and_notifications(client: TestClient) -> None:
    rec_h, rec_id = _auth(client, "lc_rec@example.com", "LC Rec", "recruiter")
    cand_h, _ = _auth(client, "lc_cand@example.com", "LC Cand", "candidate")
    other_cand_h, _ = _auth(client, "lc_other@example.com", "LC Other", "candidate")

    org = client.post("/api/v1/organizations", json={"name": "LC Org"}, headers=rec_h).json()
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Senior Engineer",
            "description": "Lead architecture.",
            "requirements": "Python SQL",
        },
        headers=rec_h,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec_h)
    app_data = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand_h).json()

    start = (datetime.now(timezone.utc) + timedelta(days=3)).replace(microsecond=0)
    iv = client.post(
        "/api/v1/interviews",
        json={
            "application_id": app_data["id"],
            "title": "Final Panel",
            "scheduled_at": start.isoformat(),
            "duration_minutes": 60,
            "interviewer_ids": [rec_id],
        },
        headers=rec_h,
    )
    assert iv.status_code == 201
    iv_id = iv.json()["id"]

    # Candidate owns and can view interview detail; other candidate is blocked
    assert client.get(f"/api/v1/interviews/{iv_id}", headers=cand_h).status_code == 200
    assert client.get(f"/api/v1/interviews/{iv_id}", headers=other_cand_h).status_code == 403

    # Candidate received interview_scheduled notification
    notes = client.get("/api/v1/notifications", headers=cand_h).json()
    assert any(n["event_type"] == "interview_scheduled" for n in notes)

    # Mark interview complete
    done = client.post(f"/api/v1/interviews/{iv_id}/complete", headers=rec_h)
    assert done.status_code == 200
    assert done.json()["status"] == "completed"

    # Submit feedback and block duplicate submission
    fb_payload = {
        "overall_rating": 5,
        "technical_score": 5,
        "communication_score": 4,
        "problem_solving_score": 5,
        "recommendation": "strong_yes",
        "strengths": "Clear architecture thinking",
    }
    fb = client.post(f"/api/v1/interviews/{iv_id}/feedback", json=fb_payload, headers=rec_h)
    assert fb.status_code == 201
    assert client.post(f"/api/v1/interviews/{iv_id}/feedback", json=fb_payload, headers=rec_h).status_code == 409

    # Candidate blocked from viewing private scorecard
    assert client.get(f"/api/v1/interviews/{iv_id}/scorecard", headers=cand_h).status_code == 403

    # Staff sees scorecard averages
    card = client.get(f"/api/v1/interviews/{iv_id}/scorecard", headers=rec_h).json()
    assert card["responses"] == 1
    assert card["averages"]["overall_rating"] == 5.0
    assert card["averages"]["communication_score"] == 4.0

    # Schedule a second interview, cancel it, verify feedback & reopen are blocked
    iv2 = client.post(
        "/api/v1/interviews",
        json={
            "application_id": app_data["id"],
            "title": "Cancelled Screen",
            "scheduled_at": (start + timedelta(days=2)).isoformat(),
            "duration_minutes": 45,
            "interviewer_ids": [rec_id],
        },
        headers=rec_h,
    ).json()
    assert client.post(f"/api/v1/interviews/{iv2['id']}/cancel", headers=rec_h).status_code == 200
    assert client.post(f"/api/v1/interviews/{iv2['id']}/feedback", json=fb_payload, headers=rec_h).status_code == 409
    assert (
        client.patch(f"/api/v1/interviews/{iv2['id']}", json={"status": "scheduled"}, headers=rec_h).status_code == 409
    )
