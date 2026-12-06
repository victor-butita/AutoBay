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


def test_invoice_mpesa_verified_closes_invoice() -> None:
    import time

    headers = _headers()
    suffix = str(int(time.time() * 1000))[-7:]

    customer = client.post(
        "/api/v1/customers",
        headers=headers,
        json={
            "first_name": "Pay",
            "last_name": "Client",
            "phone": f"+25471{suffix}",
            "email": f"pay{suffix}@example.com",
        },
    )
    assert customer.status_code == 201, customer.text
    vehicle = client.post(
        "/api/v1/vehicles",
        headers=headers,
        json={
            "customer_id": customer.json()["id"],
            "registration_number": f"KCB{suffix[-3:]}P",
            "make": "Mazda",
            "model": "Demio",
        },
    )
    assert vehicle.status_code == 201, vehicle.text
    reception = client.post(
        "/api/v1/reception",
        headers=headers,
        json={
            "customer_id": customer.json()["id"],
            "vehicle_id": vehicle.json()["id"],
            "reported_issue": "Service billing",
        },
    )
    assert reception.status_code == 201, reception.text
    job_id = reception.json()["id"]

    client.patch(f"/api/v1/work-orders/{job_id}/status", headers=headers, json={"status": "DIAGNOSIS_IN_PROGRESS"})

    quote = client.post(
        f"/api/v1/work-orders/{job_id}/quotations",
        headers=headers,
        json={
            "items": [
                {
                    "line_type": "LABOUR",
                    "description": "Full service",
                    "quantity": 1,
                    "unit_price": 5000,
                    "tax_rate": 16,
                }
            ]
        },
    )
    assert quote.status_code == 201, quote.text
    quote_id = quote.json()["id"]
    client.post(f"/api/v1/quotations/{quote_id}/send", headers=headers)
    client.post(f"/api/v1/quotations/{quote_id}/decide", headers=headers, json={"decision": "APPROVED"})

    invoice = client.post("/api/v1/invoices", headers=headers, json={"work_order_id": job_id, "quotation_id": quote_id})
    assert invoice.status_code == 201, invoice.text
    inv = invoice.json()
    assert inv["status"] == "ISSUED"
    assert float(inv["balance_due"]) > 0

    stk = client.post(
        f"/api/v1/invoices/{inv['id']}/payments/mpesa/stk",
        headers=headers,
        json={"phone": f"+25471{suffix}", "amount": inv["balance_due"]},
    )
    assert stk.status_code == 201, stk.text
    payment = stk.json()
    assert payment["status"] == "PENDING"

    # Initiate must not close invoice
    mid = client.get(f"/api/v1/invoices/{inv['id']}", headers=headers)
    assert mid.json()["status"] == "ISSUED"

    verified = client.post(
        f"/api/v1/payments/{payment['id']}/mpesa/simulate",
        headers=headers,
        json={"success": True},
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["status"] == "VERIFIED"
    assert verified.json()["provider_receipt"]

    paid = client.get(f"/api/v1/invoices/{inv['id']}", headers=headers)
    assert paid.json()["status"] == "PAID"
    assert float(paid.json()["balance_due"]) == 0

    report = client.get("/api/v1/reports/revenue", headers=headers)
    assert report.status_code == 200
    assert report.json()["invoice_count"] >= 1
