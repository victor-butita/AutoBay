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


def test_reserve_issue_and_po_receive() -> None:
    import time

    headers = _headers()
    suffix = str(int(time.time() * 1000))[-6:]

    parts = client.get("/api/v1/parts", headers=headers)
    assert parts.status_code == 200, parts.text
    assert parts.json()["total"] >= 1
    part = parts.json()["items"][0]
    part_id = part["id"]
    available_before = float(part["qty_available"])

    customer = client.post(
        "/api/v1/customers",
        headers=headers,
        json={"first_name": "Inventory", "last_name": "Tester", "phone": f"+25470{suffix}"},
    )
    assert customer.status_code == 201, customer.text
    vehicle = client.post(
        "/api/v1/vehicles",
        headers=headers,
        json={
            "customer_id": customer.json()["id"],
            "registration_number": f"KCX{suffix[-3:]}A",
            "make": "Subaru",
            "model": "Forester",
        },
    )
    assert vehicle.status_code == 201, vehicle.text
    reception = client.post(
        "/api/v1/reception",
        headers=headers,
        json={
            "customer_id": customer.json()["id"],
            "vehicle_id": vehicle.json()["id"],
            "reported_issue": "Parts install",
        },
    )
    assert reception.status_code == 201, reception.text
    job_id = reception.json()["id"]

    reserved = client.post(
        f"/api/v1/work-orders/{job_id}/parts/reserve",
        headers=headers,
        json={"part_id": part_id, "quantity": 1},
    )
    assert reserved.status_code == 201, reserved.text
    reservation_id = reserved.json()["id"]
    assert reserved.json()["status"] == "RESERVED"

    after_reserve = client.get("/api/v1/parts", headers=headers, params={"search": part["sku"]})
    assert float(after_reserve.json()["items"][0]["qty_available"]) == available_before - 1

    issued = client.post(
        f"/api/v1/part-reservations/{reservation_id}/issue",
        headers=headers,
        json={},
    )
    assert issued.status_code == 200, issued.text
    assert issued.json()["status"] == "ISSUED"

    suppliers = client.get("/api/v1/suppliers", headers=headers)
    assert suppliers.status_code == 200
    supplier_id = suppliers.json()["items"][0]["id"]

    po = client.post(
        "/api/v1/purchase-orders",
        headers=headers,
        json={
            "supplier_id": supplier_id,
            "notes": "Restock test",
            "items": [{"part_id": part_id, "quantity_ordered": 2, "unit_cost": 1000}],
        },
    )
    assert po.status_code == 201, po.text
    po_id = po.json()["id"]
    line_id = po.json()["items"][0]["id"]

    before_grn = client.get("/api/v1/parts", headers=headers, params={"search": part["sku"]})
    on_hand_before = float(before_grn.json()["items"][0]["qty_on_hand"])

    grn = client.post(
        f"/api/v1/purchase-orders/{po_id}/receive",
        headers=headers,
        json={"items": [{"purchase_order_item_id": line_id, "quantity_received": 2}]},
    )
    assert grn.status_code == 201, grn.text

    after_grn = client.get("/api/v1/parts", headers=headers, params={"search": part["sku"]})
    assert float(after_grn.json()["items"][0]["qty_on_hand"]) == on_hand_before + 2
