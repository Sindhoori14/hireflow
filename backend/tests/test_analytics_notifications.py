"""Tests for recruiter analytics, CSV formula-injection safety, notes, and email service."""

from fastapi.testclient import TestClient

from app.api.v1.analytics import _safe_csv_cell
from app.services.email import send_email


def test_csv_formula_injection_neutralized() -> None:
    assert _safe_csv_cell("=CMD|' /C calc'!A0").startswith("'")
    assert _safe_csv_cell("+123").startswith("'")
    assert _safe_csv_cell("@SUM(A1)").startswith("'")
    assert _safe_csv_cell("normal value") == "normal value"


def test_console_email_service() -> None:
    assert send_email("user@example.com", "Test", "Hello") is True


def test_analytics_and_csv_export(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "an@hf.example.com", "full_name": "Admin", "password": "Password123", "role": "admin", "organization_name": "AnalyticsCorp"},
    )
    h = {"Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'an@hf.example.com', 'password': 'Password123'}).json()['access_token']}"}

    dash = client.get("/api/v1/analytics/dashboard", headers=h)
    assert dash.status_code == 200
    assert dash.json()["open_jobs"] == 0

    funnel = client.get("/api/v1/analytics/funnel", headers=h)
    assert funnel.status_code == 200
    assert "applied" in funnel.json()["stages"]

    tth = client.get("/api/v1/analytics/time-to-hire", headers=h)
    assert tth.status_code == 200
    assert tth.json()["hired_count"] == 0

    csv_resp = client.get("/api/v1/analytics/export/applications.csv", headers=h)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
