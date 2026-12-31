"""Integration tests for internal collaboration notes, RBAC, and cross-org isolation."""

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_notes_crud_rbac_and_cross_org_isolation(client: TestClient) -> None:
    rec_a = _auth(client, "rec_na@example.com", "Rec NA", "recruiter")
    rec_b = _auth(client, "rec_nb@example.com", "Rec NB", "recruiter")
    cand = _auth(client, "cand_n@example.com", "Cand N", "candidate")

    org_a = client.post("/api/v1/organizations", json={"name": "Notes Org A"}, headers=rec_a).json()
    client.post("/api/v1/organizations", json={"name": "Notes Org B"}, headers=rec_b)
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org_a["id"],
            "title": "Security Engineer",
            "description": "Harden APIs.",
            "requirements": "Python Security",
        },
        headers=rec_a,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec_a)
    app_data = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand).json()
    base = f"/api/v1/applications/{app_data['id']}/notes"

    # Candidate blocked from reading or creating internal notes
    assert client.get(base, headers=cand).status_code == 403
    assert client.post(base, json={"content": "sneaky"}, headers=cand).status_code == 403

    # Recruiter from Org B blocked
    assert client.get(base, headers=rec_b).status_code == 403
    assert client.post(base, json={"content": "cross-org"}, headers=rec_b).status_code == 403

    # Missing application returns 404
    assert client.get("/api/v1/applications/missing/notes", headers=rec_a).status_code == 404
    assert client.post("/api/v1/applications/missing/notes", json={"content": "x"}, headers=rec_a).status_code == 404

    # Authorized recruiter creates and lists note
    created = client.post(base, json={"content": "Strong systems background", "is_private": True}, headers=rec_a)
    assert created.status_code == 201
    notes = client.get(base, headers=rec_a)
    assert notes.status_code == 200
    assert len(notes.json()) == 1
    assert notes.json()[0]["content"] == "Strong systems background"
    assert notes.json()[0]["is_private"] is True
