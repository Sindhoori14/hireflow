"""Tests for SLA monitoring, breach alerts, interview CSV export, job duplication, and org overview."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Application, Notification


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_sla_report_and_deduplicated_breach_notifications(client: TestClient, db_session: Session) -> None:
    rec = _auth(client, "p12_rec@example.com", "SLA Rec", "recruiter")
    cand = _auth(client, "p12_cand@example.com", "SLA Cand", "candidate")
    org = client.post("/api/v1/organizations", json={"name": "SLA Org"}, headers=rec).json()

    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Platform Engineer",
            "description": "Cloud and Python.",
            "requirements": "Python",
            "skills": [{"name": "python", "is_required": True}],
        },
        headers=rec,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec)
    app_data = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand).json()

    # Backdate application timestamp to simulate an SLA breach (>48h in applied stage)
    app_row = db_session.query(Application).filter(Application.id == app_data["id"]).first()
    assert app_row is not None
    app_row.updated_at = datetime.now(timezone.utc) - timedelta(hours=72)
    db_session.commit()

    sla = client.get("/api/v1/analytics/sla", params={"review_sla_hours": 48}, headers=rec)
    assert sla.status_code == 200
    assert sla.json()["overdue_count"] == 1
    assert sla.json()["overdue_applications"][0]["application_id"] == app_data["id"]

    # Triggering twice produces only one unread notification (deduplicated)
    r1 = client.post("/api/v1/analytics/sla/notify-breaches", params={"review_sla_hours": 48}, headers=rec)
    r2 = client.post("/api/v1/analytics/sla/notify-breaches", params={"review_sla_hours": 48}, headers=rec)
    assert r1.status_code == 200 and r2.status_code == 200
    notes = db_session.query(Notification).filter(Notification.event_type == "sla_breach").all()
    assert len(notes) == 1

    # Candidate is forbidden
    assert client.get("/api/v1/analytics/sla", headers=cand).status_code == 403
    assert client.post("/api/v1/analytics/sla/notify-breaches", headers=cand).status_code == 403


def test_interviews_csv_export_duplicate_job_and_org_overview(client: TestClient) -> None:
    rec1 = _auth(client, "p12_o1@example.com", "Org One Rec", "recruiter")
    rec2 = _auth(client, "p12_o2@example.com", "Org Two Rec", "recruiter")
    cand = _auth(client, "p12_c2@example.com", "Export Cand", "candidate")

    org1 = client.post("/api/v1/organizations", json={"name": "Ops Org"}, headers=rec1).json()
    client.post("/api/v1/organizations", json={"name": "Other Org"}, headers=rec2)

    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org1["id"],
            "title": "Data Engineer",
            "description": "Pipelines and SQL.",
            "requirements": "SQL Python",
            "skills": [{"name": "sql", "is_required": True}],
        },
        headers=rec1,
    ).json()

    dup = client.post(f"/api/v1/jobs/{job['id']}/duplicate", headers=rec1)
    assert dup.status_code == 201
    assert dup.json()["title"] == "Data Engineer (Copy)"
    assert dup.json()["status"] == "draft"
    assert client.post(f"/api/v1/jobs/{job['id']}/duplicate", headers=rec2).status_code == 403

    ov = client.get(f"/api/v1/organizations/{org1['id']}/overview", headers=rec1)
    assert ov.status_code == 200
    assert ov.json()["draft_jobs"] == 2
    assert ov.json()["active_members"] == 1
    assert client.get(f"/api/v1/organizations/{org1['id']}/overview", headers=rec2).status_code == 403
    assert client.get(f"/api/v1/organizations/{org1['id']}/overview", headers=cand).status_code == 403

    csv_resp = client.get("/api/v1/analytics/export/interviews.csv", headers=rec1)
    assert csv_resp.status_code == 200
    assert "interview_id,application_id,interview_type,status,scheduled_at,duration_minutes" in csv_resp.text
    assert client.get("/api/v1/analytics/export/interviews.csv", headers=cand).status_code == 403
