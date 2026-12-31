"""Integration tests for shortlisting, rejection, pipeline board, interviews, and scorecards."""

from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient


def test_pipeline_and_interview_scorecard_flow(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "rec_p@hf.example.com", "full_name": "Rec", "password": "Password123", "role": "recruiter", "organization_name": "PipeCorp"},
    )
    rec_h = {"Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'rec_p@hf.example.com', 'password': 'Password123'}).json()['access_token']}"}
    job_id = client.post("/api/v1/jobs", headers=rec_h, json={"title": "SRE", "description": "Own Kubernetes production reliability."}).json()["id"]
    client.post(f"/api/v1/jobs/{job_id}/publish", headers=rec_h)

    client.post(
        "/api/v1/auth/register",
        json={"email": "cand_p@hf.example.com", "full_name": "Cand", "password": "Password123", "role": "candidate"},
    )
    cand_h = {"Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'cand_p@hf.example.com', 'password': 'Password123'}).json()['access_token']}"}
    app_id = client.post("/api/v1/applications", headers=cand_h, json={"job_id": job_id}).json()["id"]

    # Shortlist
    assert client.post(f"/api/v1/applications/{app_id}/shortlist", headers=rec_h, json={"reason": "Great SRE background"}).status_code == 200

    # Schedule interview
    when = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    iv_resp = client.post(
        "/api/v1/interviews",
        headers=rec_h,
        json={"application_id": app_id, "title": "Technical Screen", "interview_type": "technical", "scheduled_at": when},
    )
    assert iv_resp.status_code == 201
    iv_id = iv_resp.json()["id"]

    # Submit feedback & check scorecard
    fb = client.post(
        f"/api/v1/interviews/{iv_id}/feedback",
        headers=rec_h,
        json={
            "overall_rating": 5,
            "technical_score": 5,
            "communication_score": 4,
            "problem_solving_score": 5,
            "recommendation": "strong_yes",
            "strengths": "Deep distributed systems expertise",
        },
    )
    assert fb.status_code == 201
    sc = client.get(f"/api/v1/interviews/{iv_id}/scorecard", headers=rec_h).json()
    assert sc["responses"] == 1
    assert sc["averages"]["overall_rating"] == 5.0

    # Candidate cannot read internal scorecard
    assert client.get(f"/api/v1/interviews/{iv_id}/scorecard", headers=cand_h).status_code == 403

    # Pipeline board shows candidate in interview column
    board = client.get(f"/api/v1/jobs/{job_id}/pipeline", headers=rec_h).json()
    assert board["total"] == 1
    assert len(board["stages"]["interview"]) == 1
