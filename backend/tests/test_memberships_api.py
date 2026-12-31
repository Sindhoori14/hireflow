"""Integration tests for organization memberships, invitations, and role updates."""

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_memberships_invite_list_and_role_update(client: TestClient) -> None:
    admin = _auth(client, "adm_m@example.com", "Admin M", "admin")
    outsider = _auth(client, "out_m@example.com", "Outsider", "recruiter")
    org = client.post("/api/v1/organizations", json={"name": "Members Org"}, headers=admin).json()
    base = f"/api/v1/organizations/{org['id']}"

    # Outsider cannot list or invite
    assert client.get(f"{base}/members", headers=outsider).status_code == 403
    assert (
        client.post(
            f"{base}/invitations",
            json={"email": "new@example.com", "role": "recruiter"},
            headers=outsider,
        ).status_code
        == 403
    )

    # Admin lists members and invites a recruiter
    members = client.get(f"{base}/members", headers=admin)
    assert members.status_code == 200
    assert len(members.json()) == 1
    member_id = members.json()[0]["id"]

    inv = client.post(
        f"{base}/invitations",
        json={"email": "newrec@example.com", "role": "recruiter"},
        headers=admin,
    )
    assert inv.status_code == 201
    assert inv.json()["status"] == "invited"

    # Non-existent member returns 404
    assert (
        client.patch(f"{base}/members/nonexistent", json={"role": "hiring_manager"}, headers=admin).status_code == 404
    )

    # Update role to hiring_manager, then verify non-admin cannot invite or change roles
    upd = client.patch(f"{base}/members/{member_id}", json={"role": "hiring_manager"}, headers=admin)
    assert upd.status_code == 200
    assert upd.json()["role"] == "hiring_manager"

    assert (
        client.post(
            f"{base}/invitations",
            json={"email": "denied@example.com", "role": "recruiter"},
            headers=admin,
        ).status_code
        == 403
    )
    assert client.patch(f"{base}/members/{member_id}", json={"role": "admin"}, headers=admin).status_code == 403
