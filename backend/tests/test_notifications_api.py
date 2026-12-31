"""Integration tests for in-app notifications feed and ownership isolation."""

from fastapi.testclient import TestClient

from app.models import Notification, User


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_notifications_list_filter_mark_read_and_isolation(client: TestClient, db_session) -> None:
    u1 = _auth(client, "n1@example.com", "User One", "candidate")
    u2 = _auth(client, "n2@example.com", "User Two", "candidate")

    user1 = db_session.query(User).filter(User.email == "n1@example.com").first()
    note = Notification(
        user_id=user1.id,
        event_type="application_status",
        title="Shortlisted",
        message="You have been shortlisted.",
        is_read=False,
    )
    db_session.add(note)
    db_session.commit()
    db_session.refresh(note)

    # Owner sees unread notification
    unread = client.get("/api/v1/notifications?unread_only=true", headers=u1)
    assert unread.status_code == 200
    assert len(unread.json()) == 1

    # Another user cannot mark u1's notification read
    assert client.post(f"/api/v1/notifications/{note.id}/read", headers=u2).status_code == 404

    # Owner marks notification read
    done = client.post(f"/api/v1/notifications/{note.id}/read", headers=u1)
    assert done.status_code == 200
    assert done.json()["is_read"] is True

    # Unread list is now empty; full list still shows it
    assert client.get("/api/v1/notifications?unread_only=true", headers=u1).json() == []
    assert len(client.get("/api/v1/notifications", headers=u1).json()) == 1
