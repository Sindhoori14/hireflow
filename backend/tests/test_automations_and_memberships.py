"""Tests for configurable automation rules, idempotent execution, and membership admin controls."""

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_automation_rules_crud_idempotency_and_org_isolation(client: TestClient) -> None:
    admin = _auth(client, "p13_admin@example.com", "P13 Admin", "recruiter")
    other = _auth(client, "p13_other@example.com", "P13 Other", "recruiter")
    cand = _auth(client, "p13_cand@example.com", "P13 Cand", "candidate")

    org = client.post("/api/v1/organizations", json={"name": "Auto Org"}, headers=admin).json()
    client.post("/api/v1/organizations", json={"name": "Other Auto Org"}, headers=other)

    # Reject unknown trigger / action
    bad = client.post(
        f"/api/v1/organizations/{org['id']}/automations",
        json={"name": "Bad Rule", "trigger_type": "exec_shell", "action_type": "notify_recruiter"},
        headers=admin,
    )
    assert bad.status_code == 400

    created = client.post(
        f"/api/v1/organizations/{org['id']}/automations",
        json={
            "name": "New App Alert",
            "trigger_type": "application_submitted",
            "action_type": "notify_recruiter",
            "action_config": {"title": "New Applicant", "message": "Please review."},
        },
        headers=admin,
    )
    assert created.status_code == 201
    rule_id = created.json()["id"]

    # Execute twice with same idempotency_key -> second is duplicate_suppressed
    ex1 = client.post(
        f"/api/v1/organizations/{org['id']}/automations/{rule_id}/execute",
        json={"idempotency_key": "app-evt-1"},
        headers=admin,
    ).json()
    ex2 = client.post(
        f"/api/v1/organizations/{org['id']}/automations/{rule_id}/execute",
        json={"idempotency_key": "app-evt-1"},
        headers=admin,
    ).json()
    assert ex1["status"] == "completed" and ex1["duplicate_suppressed"] is False
    assert ex2["duplicate_suppressed"] is True

    # Disable rule -> new execution is skipped
    client.patch(
        f"/api/v1/organizations/{org['id']}/automations/{rule_id}",
        json={"is_enabled": False},
        headers=admin,
    )
    ex3 = client.post(
        f"/api/v1/organizations/{org['id']}/automations/{rule_id}/execute",
        json={"idempotency_key": "app-evt-2"},
        headers=admin,
    ).json()
    assert ex3["status"] == "skipped"

    history = client.get(f"/api/v1/organizations/{org['id']}/automation-executions", headers=admin)
    assert history.status_code == 200
    assert len(history.json()) == 2

    # Strict cross-org and candidate isolation
    assert client.get(f"/api/v1/organizations/{org['id']}/automations", headers=other).status_code == 403
    assert client.get(f"/api/v1/organizations/{org['id']}/automations", headers=cand).status_code == 403

    # Delete rule
    assert client.delete(f"/api/v1/organizations/{org['id']}/automations/{rule_id}", headers=admin).status_code == 204


def test_membership_invitations_and_self_escalation_guards(client: TestClient) -> None:
    admin = _auth(client, "p13_madmin@example.com", "Member Admin", "recruiter")
    other = _auth(client, "p13_mother@example.com", "Other Admin", "recruiter")
    org = client.post("/api/v1/organizations", json={"name": "Member Org"}, headers=admin).json()
    client.post("/api/v1/organizations", json={"name": "Stranger Org"}, headers=other)

    inv = client.post(
        f"/api/v1/organizations/{org['id']}/invitations",
        json={"email": "newrec@example.com", "role": "recruiter"},
        headers=admin,
    )
    assert inv.status_code == 201
    inv_id = inv.json()["id"]

    # Duplicate active invitation is rejected with 409
    dup_inv = client.post(
        f"/api/v1/organizations/{org['id']}/invitations",
        json={"email": "NEWREC@example.com", "role": "recruiter"},
        headers=admin,
    )
    assert dup_inv.status_code == 409

    # Updating organization settings emits an audit event
    upd_org = client.patch(
        f"/api/v1/organizations/{org['id']}",
        json={"description": "Updated description", "retention_days": 180},
        headers=admin,
    )
    assert upd_org.status_code == 200
    logs = client.get(
        f"/api/v1/organizations/{org['id']}/audit-logs",
        params={"action": "organization.updated"},
        headers=admin,
    )
    assert logs.status_code == 200
    assert len(logs.json()) == 1

    listed = client.get(f"/api/v1/organizations/{org['id']}/invitations", headers=admin)
    assert listed.status_code == 200
    assert listed.json()[0]["email"] == "newrec@example.com"
    assert "token_hash" not in listed.json()[0]

    # Cross-org admin blocked
    assert client.get(f"/api/v1/organizations/{org['id']}/invitations", headers=other).status_code == 403

    # Revoke invitation
    assert client.delete(f"/api/v1/organizations/{org['id']}/invitations/{inv_id}", headers=admin).status_code == 204

    # Self-deactivation is forbidden for the active admin
    members = client.get(f"/api/v1/organizations/{org['id']}/members", headers=admin).json()
    self_member_id = members[0]["id"]
    assert (
        client.post(
            f"/api/v1/organizations/{org['id']}/members/{self_member_id}/deactivate",
            headers=admin,
        ).status_code
        == 403
    )
