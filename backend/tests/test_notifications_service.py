"""Tests for notification duplicate suppression, read-all, and status-change notifications."""

from fastapi.testclient import TestClient

from app.models import Notification, User
from app.services.notification_service import create_notification_once


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_create_notification_once_suppresses_unread_duplicates(client: TestClient, db_session) -> None:
    u_hdr = _auth(client, "dup_n@example.com", "Dup User", "candidate")
    user = db_session.query(User).filter(User.email == "dup_n@example.com").first()

    n1 = create_notification_once(
        db_session,
        user_id=user.id,
        event_type="application_status",
        title="Shortlisted",
        message="You were shortlisted.",
    )
    n2 = create_notification_once(
        db_session,
        user_id=user.id,
        event_type="application_status",
        title="Shortlisted",
        message="You were shortlisted.",
    )
    db_session.commit()
    assert n1.id == n2.id
    assert db_session.query(Notification).filter(Notification.user_id == user.id).count() == 1

    # read-all clears all unread notifications for the user
    cleared = client.post("/api/v1/notifications/read-all", headers=u_hdr)
    assert cleared.status_code == 200
    assert cleared.json()["updated"] == 1
    assert client.get("/api/v1/notifications?unread_only=true", headers=u_hdr).json() == []


def test_status_update_creates_candidate_notification(client: TestClient) -> None:
    rec = _auth(client, "sn_rec@example.com", "SN Rec", "recruiter")
    cand = _auth(client, "sn_cand@example.com", "SN Cand", "candidate")
    org = client.post("/api/v1/organizations", json={"name": "Notif Org"}, headers=rec).json()
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "DevOps Engineer",
            "description": "Manage cloud infrastructure.",
            "requirements": "Docker Kubernetes",
        },
        headers=rec,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec)
    app_data = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand).json()

    resp = client.patch(
        f"/api/v1/applications/{app_data['id']}/status",
        json={"status": "shortlisted", "reason": "Strong fit"},
        headers=rec,
    )
    assert resp.status_code == 200

    notes = client.get("/api/v1/notifications?unread_only=true", headers=cand).json()
    assert len(notes) == 1
    assert "shortlisted" in notes[0]["title"].lower()
