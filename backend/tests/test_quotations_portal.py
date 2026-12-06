from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _staff_headers() -> dict:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@autobay.co.ke", "password": "ChangeMe123!"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _customer_headers() -> dict:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "jane@example.com", "password": "ChangeMe123!"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_quotation_send_and_portal_approve() -> None:
    import time

    staff = _staff_headers()
    suffix = str(int(time.time() * 1000))[-7:]

    # Link Jane's customer profile; create a dedicated vehicle/job for her.
    me = client.get("/api/v1/portal/me", headers=_customer_headers())
    assert me.status_code == 200, me.text
    customer_id = me.json()["customer_id"]

    vehicle = client.post(
        "/api/v1/vehicles",
        headers=staff,
        json={
            "customer_id": customer_id,
            "registration_number": f"KDA{suffix[-3:]}Z",
            "make": "Toyota",
            "model": "Axio",
            "year": 2018,
            "current_mileage": 81000,
            "fuel_type": "Petrol",
        },
    )
    assert vehicle.status_code == 201, vehicle.text
    vehicle_id = vehicle.json()["id"]

    reception = client.post(
        "/api/v1/reception",
        headers=staff,
        json={
            "customer_id": customer_id,
            "vehicle_id": vehicle_id,
            "reported_issue": "Brake pads worn",
            "service_category": "Brakes",
            "odometer_in": 81120,
            "fuel_level": "HALF",
        },
    )
    assert reception.status_code == 201, reception.text
    job_id = reception.json()["id"]

    client.patch(
        f"/api/v1/work-orders/{job_id}/status",
        headers=staff,
        json={"status": "DIAGNOSIS_IN_PROGRESS"},
    )

    quotation = client.post(
        f"/api/v1/work-orders/{job_id}/quotations",
        headers=staff,
        json={
            "customer_message": "Brake pad replacement estimate",
            "discount_amount": 0,
            "items": [
                {
                    "line_type": "LABOUR",
                    "description": "Replace front brake pads",
                    "quantity": 1,
                    "unit_price": 4500,
                    "tax_rate": 16,
                },
                {
                    "line_type": "PART",
                    "description": "Front brake pad set",
                    "quantity": 1,
                    "unit_price": 6200,
                    "tax_rate": 16,
                },
            ],
        },
    )
    assert quotation.status_code == 201, quotation.text
    quote = quotation.json()
    assert quote["status"] == "DRAFT"
    assert float(quote["total"]) > 0

    sent = client.post(f"/api/v1/quotations/{quote['id']}/send", headers=staff)
    assert sent.status_code == 200, sent.text
    assert sent.json()["status"] == "AWAITING_APPROVAL"

    job = client.get(f"/api/v1/work-orders/{job_id}", headers=staff)
    assert job.json()["status"] == "AWAITING_CUSTOMER_APPROVAL"

    portal_quotes = client.get(
        f"/api/v1/portal/jobs/{job_id}/quotations",
        headers=_customer_headers(),
    )
    assert portal_quotes.status_code == 200, portal_quotes.text
    assert len(portal_quotes.json()["items"]) == 1

    approved = client.post(
        f"/api/v1/portal/quotations/{quote['id']}/decide",
        headers=_customer_headers(),
        json={"decision": "APPROVED", "comment": "Please proceed"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "APPROVED"

    job_after = client.get(f"/api/v1/work-orders/{job_id}", headers=staff)
    assert job_after.json()["status"] == "APPROVED"
