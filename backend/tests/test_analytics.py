from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _headers() -> dict:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@autobay.co.ke", "password": "ChangeMe123!"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_analytics_bundle_and_audit_logs() -> None:
    headers = _headers()

    bundle = client.get("/api/v1/analytics", params={"days": 7}, headers=headers)
    assert bundle.status_code == 200, bundle.text
    body = bundle.json()
    assert "weekly" in body
    assert "operations" in body
    assert "financial" in body
    assert "inventory" in body
    assert body["weekly"]["customers_total"] >= 1
    assert body["financial"]["currency"] == "KES"

    weekly = client.get("/api/v1/analytics/weekly", params={"days": 14}, headers=headers)
    assert weekly.status_code == 200
    assert weekly.json()["jobs_opened_period"] >= 0

    financial = client.get("/api/v1/analytics/financial", headers=headers)
    assert financial.status_code == 200
    assert "outstanding_total" in financial.json()

    audits = client.get("/api/v1/audit-logs", params={"page_size": 20}, headers=headers)
    assert audits.status_code == 200, audits.text
    payload = audits.json()
    assert payload["total"] >= 1
    assert payload["items"]
    assert "action" in payload["items"][0]

    assert "series" in body
    assert "staff" in body
    assert "invoices" in body
    assert "payments" in body

    detail = client.get(f"/api/v1/audit-logs/{payload['items'][0]['id']}", headers=headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["id"] == payload["items"][0]["id"]

    finance_csv = client.get("/api/v1/analytics/export/finance.csv", params={"days": 7}, headers=headers)
    assert finance_csv.status_code == 200
    assert "invoice" in finance_csv.text.splitlines()[0] or "section" in finance_csv.text

    staff_csv = client.get("/api/v1/analytics/export/staff.csv", params={"days": 7}, headers=headers)
    assert staff_csv.status_code == 200
    assert "full_name" in staff_csv.text
