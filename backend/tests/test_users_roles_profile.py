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


def test_forgot_and_reset_password_flow() -> None:
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "jane@example.com"})
    assert forgot.status_code == 200, forgot.text
    body = forgot.json()
    assert body["reset_token"]
    token = body["reset_token"]

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "FreshPass123!"},
    )
    assert reset.status_code == 200, reset.text

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "jane@example.com", "password": "ChangeMe123!"},
    )
    assert bad.status_code == 401

    good = client.post(
        "/api/v1/auth/login",
        json={"email": "jane@example.com", "password": "FreshPass123!"},
    )
    assert good.status_code == 200

    # Restore demo password for other tests.
    staff = _staff_headers()
    users = client.get("/api/v1/users", headers=staff, params={"search": "jane@example.com"})
    assert users.status_code == 200
    jane = next(u for u in users.json()["items"] if u["email"] == "jane@example.com")
    restore = client.post(
        f"/api/v1/users/{jane['id']}/reset-password",
        headers=staff,
        json={"new_password": "ChangeMe123!"},
    )
    assert restore.status_code == 200, restore.text


def test_portal_profile_update() -> None:
    headers = _customer_headers()
    profile = client.get("/api/v1/portal/profile", headers=headers)
    assert profile.status_code == 200, profile.text
    updated = client.patch(
        "/api/v1/portal/profile",
        headers=headers,
        json={"city": "Nakuru", "address_line": "12 Lake Road"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["city"] == "Nakuru"
    assert updated.json()["address_line"] == "12 Lake Road"


def test_admin_create_user_and_role_matrix() -> None:
    import time

    staff = _staff_headers()
    suffix = str(int(time.time() * 1000))[-6:]
    created = client.post(
        "/api/v1/users",
        headers=staff,
        json={
            "email": f"baytech{suffix}@autobay.co.ke",
            "full_name": "Bay Tech",
            "phone": f"+25471122{suffix[-4:]}",
            "password": "TempPass123!",
            "role_codes": ["service_advisor"],
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["is_staff"] is True

    matrix = client.get("/api/v1/roles/matrix", headers=staff)
    assert matrix.status_code == 200, matrix.text
    roles = matrix.json()["roles"]
    advisor = next(r for r in roles if r["code"] == "service_advisor")
    # Keep existing perms (idempotent save).
    saved = client.put(
        f"/api/v1/roles/{advisor['id']}/permissions",
        headers=staff,
        json={"permission_codes": advisor["permission_codes"]},
    )
    assert saved.status_code == 200, saved.text
