"""Tests for organization lifecycle, duplicate slugs, and membership deactivate/reactivate workflows."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import OrganizationMembership


def _auth(client: TestClient, email: str, name: str, role: str) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    ).json()
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}, reg["id"]


def test_organization_duplicate_slug_get_update_and_permissions(client: TestClient, db_session: Session) -> None:
    admin, _ = _auth(client, "p24_oadm@example.com", "Org Admin", "recruiter")
    member_hdr, member_uid = _auth(client, "p24_omem@example.com", "Org Member", "recruiter")

    o1 = client.post("/api/v1/organizations", json={"name": "Shared Corp"}, headers=admin)
    o2 = client.post("/api/v1/organizations", json={"name": "Shared Corp"}, headers=admin)
    assert o1.status_code == 201 and o2.status_code == 201
    assert o1.json()["slug"] != o2.json()["slug"]
    org_id = o1.json()["id"]

    # Retrieve org
    fetched = client.get(f"/api/v1/organizations/{org_id}", headers=admin)
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Shared Corp"

    # Add a non-admin recruiter membership directly to exercise member admin endpoints
    mem = OrganizationMembership(organization_id=org_id, user_id=member_uid, role="recruiter", is_active=True)
    db_session.add(mem)
    db_session.commit()
    db_session.refresh(mem)

    # Non-admin cannot update org settings, view/revoke invitations, or deactivate/reactivate members
    assert client.patch(f"/api/v1/organizations/{org_id}", json={"description": "Nope"}, headers=member_hdr).status_code == 403
    assert client.get(f"/api/v1/organizations/{org_id}/invitations", headers=member_hdr).status_code == 403
    assert client.delete(f"/api/v1/organizations/{org_id}/invitations/missing", headers=member_hdr).status_code == 403
    assert client.post(f"/api/v1/organizations/{org_id}/members/{mem.id}/deactivate", headers=member_hdr).status_code == 403
    assert client.post(f"/api/v1/organizations/{org_id}/members/{mem.id}/reactivate", headers=member_hdr).status_code == 403

    # Admin missing resources return 404
    assert client.delete(f"/api/v1/organizations/{org_id}/invitations/missing", headers=admin).status_code == 404
    assert client.post(f"/api/v1/organizations/{org_id}/members/missing/deactivate", headers=admin).status_code == 404
    assert client.post(f"/api/v1/organizations/{org_id}/members/missing/reactivate", headers=admin).status_code == 404

    # Admin deactivates then reactivates member
    deact = client.post(f"/api/v1/organizations/{org_id}/members/{mem.id}/deactivate", headers=admin)
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    react = client.post(f"/api/v1/organizations/{org_id}/members/{mem.id}/reactivate", headers=admin)
    assert react.status_code == 200
    assert react.json()["is_active"] is True
