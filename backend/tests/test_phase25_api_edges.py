"""Phase 25 edge-case and RBAC tests for applications, jobs, automations, and analytics."""

from unittest.mock import patch

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_analytics_no_org_defaults_and_date_filters(client: TestClient) -> None:
    orphan = _auth(client, "p25_orphan@example.com", "Orphan Rec", "recruiter")
    cand = _auth(client, "p25_acand@example.com", "Analytics Cand", "candidate")

    # Staff without org gets safe zeroed payloads across all analytics endpoints
    assert client.get("/api/v1/analytics/dashboard", headers=orphan).json()["open_jobs"] == 0
    assert client.get("/api/v1/analytics/summary", headers=orphan).json()["total_applications"] == 0
    assert client.get("/api/v1/analytics/funnel", headers=orphan).json()["stages"]["applied"] == 0
    assert client.get("/api/v1/analytics/time-to-hire", headers=orphan).json()["hired_count"] == 0
    assert client.get("/api/v1/analytics/sla", headers=orphan).json()["overdue_count"] == 0
    assert client.post("/api/v1/analytics/sla/notify-breaches", headers=orphan).json()["notifications_sent"] == 0

    # Candidate is forbidden
    assert client.get("/api/v1/analytics/dashboard", headers=cand).status_code == 403
    assert client.get("/api/v1/analytics/summary", headers=cand).status_code == 403
    assert client.get("/api/v1/analytics/funnel", headers=cand).status_code == 403
    assert client.get("/api/v1/analytics/time-to-hire", headers=cand).status_code == 403

    # Naive date-range filters accepted cleanly
    client.post("/api/v1/organizations", json={"name": "Analytics25 Org"}, headers=orphan)
    summ = client.get(
        "/api/v1/analytics/summary",
        params={"from_date": "2026-01-01T00:00:00", "to_date": "2027-01-01T00:00:00"},
        headers=orphan,
    )
    assert summ.status_code == 200
    assert summ.json()["total_applications"] == 0


def test_automations_filters_errors_and_missing_records(client: TestClient) -> None:
    admin = _auth(client, "p25_auto@example.com", "Auto Admin", "recruiter")
    org = client.post("/api/v1/organizations", json={"name": "Auto25 Org"}, headers=admin).json()
    base = f"/api/v1/organizations/{org['id']}"

    bad_action = client.post(
        f"{base}/automations",
        json={"name": "Bad Action", "trigger_type": "application_submitted", "action_type": "run_cmd"},
        headers=admin,
    )
    assert bad_action.status_code == 400

    assert client.patch(f"{base}/automations/missing", json={"is_enabled": False}, headers=admin).status_code == 404
    assert client.delete(f"{base}/automations/missing", headers=admin).status_code == 404
    assert client.post(f"{base}/automations/missing/execute", json={"idempotency_key": "k-1"}, headers=admin).status_code == 404

    rule = client.post(
        f"{base}/automations",
        json={"name": "Notify Rule", "trigger_type": "application_submitted", "action_type": "notify_recruiter"},
        headers=admin,
    ).json()

    assert len(client.get(f"{base}/automations", params={"enabled": True}, headers=admin).json()) == 1
    assert len(client.get(f"{base}/automations", params={"enabled": False}, headers=admin).json()) == 0

    with patch("app.api.v1.automations.create_notification_once", side_effect=RuntimeError("boom")):
        ex = client.post(
            f"{base}/automations/{rule['id']}/execute",
            json={"idempotency_key": "fail-evt-1"},
            headers=admin,
        )
    assert ex.status_code == 200
    assert ex.json()["status"] == "failed"

    failed_hist = client.get(f"{base}/automation-executions", params={"status": "failed"}, headers=admin)
    assert failed_hist.status_code == 200
    assert len(failed_hist.json()) == 1


def test_jobs_and_applications_rbac_and_missing_edges(client: TestClient) -> None:
    orphan = _auth(client, "p25_jorphan@example.com", "Orphan J", "recruiter")
    rec = _auth(client, "p25_jrec@example.com", "Job Rec", "recruiter")
    cand = _auth(client, "p25_jcand@example.com", "Job Cand", "candidate")

    # Orphan recruiter gets empty list and cannot create jobs
    assert client.get("/api/v1/jobs", headers=orphan).json()["total"] == 0
    assert (
        client.post(
            "/api/v1/jobs",
            json={"title": "No Org Job", "description": "Valid description text", "requirements": "Python"},
            headers=orphan,
        ).status_code
        == 400
    )

    # Candidate cannot mutate jobs
    assert (
        client.post(
            "/api/v1/jobs",
            json={"title": "Denied", "description": "Valid description text", "requirements": "Python"},
            headers=cand,
        ).status_code
        == 403
    )
    assert client.post("/api/v1/jobs/missing/publish", headers=cand).status_code == 403
    assert client.post("/api/v1/jobs/missing/unpublish", headers=cand).status_code == 403
    assert client.post("/api/v1/jobs/missing/duplicate", headers=cand).status_code == 403

    org = client.post("/api/v1/organizations", json={"name": "Edge25 Org"}, headers=rec).json()
    assert (
        client.post(
            "/api/v1/jobs",
            json={
                "organization_id": org["id"],
                "title": "Bad Salary",
                "description": "Valid description text",
                "requirements": "Python",
                "salary_min": 200000,
                "salary_max": 100000,
            },
            headers=rec,
        ).status_code
        == 400
    )
    assert client.post("/api/v1/jobs/missing/publish", headers=rec).status_code == 404
    assert client.post("/api/v1/jobs/missing/unpublish", headers=rec).status_code == 404
    assert client.post("/api/v1/jobs/missing/duplicate", headers=rec).status_code == 404

    # Applications missing job / missing application
    assert client.post("/api/v1/applications", json={"job_id": "missing-job"}, headers=cand).status_code == 404
    assert client.get("/api/v1/applications/missing-app", headers=cand).status_code == 404
    assert client.post("/api/v1/applications/missing-app/withdraw", headers=cand).status_code == 404
