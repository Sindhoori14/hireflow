"""Tests for interview listing, rescheduling, interviewer assignment, scorecard, and RBAC."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    ).json()
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}, reg["id"]


def test_interview_mine_reschedule_assign_scorecard_and_rbac(client: TestClient) -> None:
    rec, rec_id = _auth(client, "p23_rec@example.com", "P23 Rec", "recruiter")
    other, _ = _auth(client, "p23_orec@example.com", "P23 Other Rec", "recruiter")
    cand, _ = _auth(client, "p23_icand@example.com", "P23 Cand", "candidate")
    stranger, _ = _auth(client, "p23_stranger@example.com", "P23 Stranger", "candidate")

    # Candidate with no profile sees empty /interviews/mine
    assert client.get("/api/v1/interviews/mine", headers=stranger).json() == []

    org = client.post("/api/v1/organizations", json={"name": "Int23 Org"}, headers=rec).json()
    client.post("/api/v1/organizations", json={"name": "OtherInt23 Org"}, headers=other)

    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Backend Lead",
            "description": "Python APIs.",
            "requirements": "Python",
            "skills": [{"name": "python", "is_required": True}],
        },
        headers=rec,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec)
    app_id = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand).json()["id"]

    start_at = (datetime.now(timezone.utc) + timedelta(days=3)).replace(microsecond=0)
    created = client.post(
        "/api/v1/interviews",
        json={
            "application_id": app_id,
            "title": "Tech Screen",
            "interview_type": "technical",
            "scheduled_at": start_at.isoformat(),
            "duration_minutes": 45,
        },
        headers=rec,
    )
    assert created.status_code == 201
    iv_id = created.json()["id"]

    # Missing interview / unauthorized RBAC checks
    assert client.get("/api/v1/interviews/missing", headers=rec).status_code == 404
    assert client.get(f"/api/v1/interviews/{iv_id}", headers=stranger).status_code == 403
    assert client.get(f"/api/v1/interviews/{iv_id}", headers=other).status_code == 403
    assert client.patch("/api/v1/interviews/missing", json={"title": "Updated Title"}, headers=rec).status_code == 404
    assert client.patch(f"/api/v1/interviews/{iv_id}", json={"title": "Updated Title"}, headers=cand).status_code == 403
    assert client.post(f"/api/v1/interviews/{iv_id}/interviewers", json={"interviewer_id": rec_id}, headers=cand).status_code == 403
    assert client.post("/api/v1/interviews/missing/interviewers", json={"interviewer_id": rec_id}, headers=rec).status_code == 404
    assert client.get("/api/v1/interviews/missing/scorecard", headers=rec).status_code == 404

    # Empty scorecard before feedback
    empty_sc = client.get(f"/api/v1/interviews/{iv_id}/scorecard", headers=rec)
    assert empty_sc.status_code == 200
    assert empty_sc.json()["responses"] == 0

    # Candidate sees own interview in /mine
    cand_mine = client.get("/api/v1/interviews/mine", headers=cand)
    assert cand_mine.status_code == 200
    assert [i["id"] for i in cand_mine.json()] == [iv_id]

    # Assign recruiter as interviewer; duplicate assignment returns 409
    assigned = client.post(
        f"/api/v1/interviews/{iv_id}/interviewers",
        json={"interviewer_id": rec_id},
        headers=rec,
    )
    assert assigned.status_code == 201
    dup = client.post(
        f"/api/v1/interviews/{iv_id}/interviewers",
        json={"interviewer_id": rec_id},
        headers=rec,
    )
    assert dup.status_code == 409

    # Staff sees assigned interview in /mine
    rec_mine = client.get("/api/v1/interviews/mine", headers=rec)
    assert rec_mine.status_code == 200
    assert [i["id"] for i in rec_mine.json()] == [iv_id]

    # Reschedule and update metadata
    new_time = (start_at + timedelta(days=1)).isoformat()
    resched = client.patch(
        f"/api/v1/interviews/{iv_id}",
        json={
            "title": "Deep Dive",
            "scheduled_at": new_time,
            "duration_minutes": 60,
            "meeting_link": "https://meet.example.com/room-1",
            "location": "Remote",
        },
        headers=rec,
    )
    assert resched.status_code == 200
    assert resched.json()["title"] == "Deep Dive"
    assert resched.json()["duration_minutes"] == 60
