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


def test_reception_and_status_flow() -> None:
    import time

    headers = _headers()
    suffix = str(int(time.time() * 1000))[-7:]
    customer = client.post(
        "/api/v1/customers",
        headers=headers,
        json={
            "first_name": "Brian",
            "last_name": "Mwangi",
            "phone": f"+25472{suffix}",
            "city": "Nakuru",
        },
    )
    assert customer.status_code == 201, customer.text
    customer_id = customer.json()["id"]

    vehicle = client.post(
        "/api/v1/vehicles",
        headers=headers,
        json={
            "customer_id": customer_id,
            "registration_number": f"KDH{suffix[-3:]}C",
            "make": "Nissan",
            "model": "X-Trail",
            "year": 2019,
            "current_mileage": 64000,
            "fuel_type": "Petrol",
        },
    )
    assert vehicle.status_code == 201, vehicle.text
    vehicle_id = vehicle.json()["id"]

    reception = client.post(
        "/api/v1/reception",
        headers=headers,
        json={
            "customer_id": customer_id,
            "vehicle_id": vehicle_id,
            "reported_issue": "AC not cooling",
            "service_category": "Electrical",
            "odometer_in": 64110,
            "fuel_level": "HALF",
            "priority": "NORMAL",
        },
    )
    assert reception.status_code == 201, reception.text
    body = reception.json()
    assert body["status"] == "INSPECTION_PENDING"
    assert body["job_card_number"].startswith("JC-")
    tracking = body["tracking"]
    assert tracking["current_stage_code"] == "received"
    assert tracking["percent_complete"] == 0
    assert len(tracking["stages"]) == 7
    assert tracking["stages"][0]["state"] == "current"

    moved = client.patch(
        f"/api/v1/work-orders/{body['id']}/status",
        headers=headers,
        json={"status": "DIAGNOSIS_IN_PROGRESS", "reason": "Technician assigned"},
    )
    assert moved.status_code == 200, moved.text
    moved_body = moved.json()
    assert moved_body["status"] == "DIAGNOSIS_IN_PROGRESS"
    assert moved_body["tracking"]["current_stage_code"] == "diagnosis"
    assert moved_body["tracking"]["stages"][0]["state"] == "completed"
    assert moved_body["tracking"]["stages"][1]["state"] == "current"
    assert moved_body["tracking"]["percent_complete"] > 0

    board = client.get("/api/v1/work-orders/board", headers=headers)
    assert board.status_code == 200
    assert "DIAGNOSIS_IN_PROGRESS" in board.json()["columns"]
    board_job = next(
        job
        for job in board.json()["columns"]["DIAGNOSIS_IN_PROGRESS"]
        if job["id"] == body["id"]
    )
    assert board_job["tracking"]["current_stage_label"] == "Diagnosis"
