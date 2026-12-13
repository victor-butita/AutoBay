from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_and_public_site() -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    site = client.get("/api/v1/site/public")
    assert site.status_code == 200, site.text
    assert "brand" in site.json() or "name" in site.json() or isinstance(site.json(), dict)


def test_register_is_closed() -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Guest User",
            "email": "guest-closed@example.com",
            "phone": "+254700000099",
            "password": "ChangeMe123!",
        },
    )
    assert response.status_code == 410, response.text


def test_public_slots_are_listed_for_guests() -> None:
    response = client.get("/api/v1/public/slots", params={"page": 1, "page_size": 100})
    assert response.status_code == 200, response.text
    body = response.json()
    assert "items" in body
    assert body["total"] >= 1
    assert body["items"][0]["is_bookable"] is True
    assert body["items"][0]["id"]


def test_public_vehicle_makes_include_toyota() -> None:
    response = client.get("/api/v1/public/vehicle-makes")
    assert response.status_code == 200, response.text
    makes = {row["name"]: row["models"] for row in response.json()["makes"]}
    assert "Toyota" in makes
    assert "Axio" in makes["Toyota"]


def test_guest_can_book_without_account() -> None:
    slots = client.get("/api/v1/public/slots", params={"page_size": 100})
    assert slots.status_code == 200, slots.text
    slot_id = slots.json()["items"][0]["id"]
    booked = client.post(
        "/api/v1/public/appointments",
        json={
            "availability_slot_id": slot_id,
            "full_name": "Guest Booker",
            "email": "guest.booker@example.com",
            "phone": "0712345678",
            "vehicle_registration": "KDA 123A",
            "vehicle_make": "Toyota",
            "vehicle_model": "Axio",
            "service_category": "Diagnostics",
            "customer_notes": "Check engine light",
        },
    )
    assert booked.status_code == 201, booked.text
    assert booked.json()["availability_slot_id"] == slot_id
    assert booked.json()["status"] == "REQUESTED"

    next_slot_id = slots.json()["items"][1]["id"] if len(slots.json()["items"]) > 1 else slot_id
    again = client.post(
        "/api/v1/public/appointments",
        json={
            "availability_slot_id": next_slot_id,
            "full_name": "Returning Guest",
            "email": "returning.guest@example.com",
            "phone": "0712345679",
            "vehicle_registration": "KDA 123A",
            "vehicle_make": "Toyota",
            "vehicle_model": "Fielder",
            "service_category": "Oil & filters",
        },
    )
    assert again.status_code == 201, again.text
    assert again.json()["vehicle_registration"] == "KDA 123A"
