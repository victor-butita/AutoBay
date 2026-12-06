from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _login() -> dict:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@autobay.co.ke", "password": "ChangeMe123!"},
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login_and_me() -> None:
    headers = _login()
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "owner@autobay.co.ke"
    assert "garage_owner" in body["roles"]
    assert "customers.create" in body["permissions"]


def test_customer_and_vehicle_flow() -> None:
    headers = _login()
    phone = "+254711000999"
    customer = client.post(
        "/api/v1/customers",
        headers=headers,
        json={
            "first_name": "Test",
            "last_name": "Driver",
            "phone": phone,
            "email": "testdriver@example.com",
            "city": "Nairobi",
        },
    )
    assert customer.status_code == 201, customer.text
    customer_id = customer.json()["id"]

    vehicle = client.post(
        "/api/v1/vehicles",
        headers=headers,
        json={
            "customer_id": customer_id,
            "registration_number": "KDB 999Z",
            "make": "Subaru",
            "model": "Forester",
            "year": 2020,
            "fuel_type": "Petrol",
            "current_mileage": 32000,
        },
    )
    assert vehicle.status_code == 201, vehicle.text
    assert vehicle.json()["registration_number"] == "KDB999Z"

    listed = client.get("/api/v1/customers", headers=headers, params={"search": "Driver"})
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1
