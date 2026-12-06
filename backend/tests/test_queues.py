from datetime import datetime, timedelta, timezone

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


def test_staff_publish_and_portal_books_without_overbooking() -> None:
    staff = _staff_headers()
    customer = _customer_headers()

    starts = datetime.now(timezone.utc) + timedelta(days=2, hours=3)
    ends = starts + timedelta(hours=1)

    created = client.post(
        "/api/v1/queues/slots",
        headers=staff,
        json={
            "starts_at": starts.isoformat(),
            "ends_at": ends.isoformat(),
            "capacity": 1,
            "service_category": "General service",
            "label": "Single-bay test queue",
        },
    )
    assert created.status_code == 201, created.text
    slot = created.json()
    assert slot["remaining"] == 1
    assert slot["is_bookable"] is True
    slot_id = slot["id"]

    portal_slots = client.get("/api/v1/portal/queues/slots", headers=customer)
    assert portal_slots.status_code == 200, portal_slots.text
    ids = {item["id"] for item in portal_slots.json()["items"]}
    assert slot_id in ids

    first = client.post(
        "/api/v1/portal/appointments",
        headers=customer,
        json={
            "availability_slot_id": slot_id,
            "service_category": "General service",
            "customer_notes": "Brakes squealing",
        },
    )
    assert first.status_code == 201, first.text
    assert first.json()["availability_slot_id"] == slot_id
    assert first.json()["status"] == "REQUESTED"

    second = client.post(
        "/api/v1/portal/appointments",
        headers=customer,
        json={
            "availability_slot_id": slot_id,
            "customer_notes": "Should be rejected — full",
        },
    )
    assert second.status_code == 409, second.text

    after = client.get(f"/api/v1/queues/slots", headers=staff, params={"page_size": 100})
    assert after.status_code == 200
    refreshed = next(item for item in after.json()["items"] if item["id"] == slot_id)
    assert refreshed["booked_count"] == 1
    assert refreshed["remaining"] == 0
    assert refreshed["is_bookable"] is False


def test_bulk_day_queue_publish() -> None:
    staff = _staff_headers()
    day = (datetime.now(timezone.utc) + timedelta(days=3)).date().isoformat()
    response = client.post(
        "/api/v1/queues/slots/bulk",
        headers=staff,
        json={
            "day": day,
            "start_time": "09:00:00",
            "end_time": "12:00:00",
            "slot_minutes": 60,
            "capacity": 2,
            "label_prefix": "UAT bay",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["total"] == 3
