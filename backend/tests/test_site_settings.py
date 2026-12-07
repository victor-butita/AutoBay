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


def test_public_site_and_admin_update() -> None:
    public = client.get("/api/v1/site/public")
    assert public.status_code == 200, public.text
    assert public.json()["brand"]
    assert public.json()["hero_headline"]

    staff = _staff_headers()
    admin = client.get("/api/v1/site/settings", headers=staff)
    assert admin.status_code == 200, admin.text
    assert "password_set" in admin.json()["email"]
    assert "payments" in admin.json()
    assert "passkey_set" in admin.json()["payments"]

    updated = client.put(
        "/api/v1/site/settings",
        headers=staff,
        json={
            "public": {
                "brand": "AutoBay Prestige",
                "hero_headline": "Custom headline from admin",
                "offers": [
                    {
                        "id": "spring",
                        "title": "Spring service",
                        "description": "Seasonal labour deal",
                        "discount_label": "15% labour",
                        "code": "SPRING15",
                        "active": True,
                        "highlight": True,
                    }
                ],
            },
            "email": {
                "enabled": True,
                "host": "smtp.example.com",
                "port": 587,
                "username": "noreply@autobay.co.ke",
                "password": "smtp-secret",
                "from_name": "AutoBay",
                "from_address": "noreply@autobay.co.ke",
                "use_tls": True,
            },
            "payments": {
                "currency": "KES",
                "cash_enabled": True,
                "bank_enabled": True,
                "bank_name": "Equity Bank",
                "bank_account_name": "AutoBay Service Centre",
                "bank_account_number": "0123456789",
                "bank_branch": "Industrial Area",
                "mpesa_enabled": True,
                "mpesa_environment": "sandbox",
                "mpesa_consumer_key": "test-key",
                "mpesa_consumer_secret": "test-secret",
                "mpesa_short_code": "174379",
                "mpesa_passkey": "test-passkey",
                "mpesa_callback_url": "https://example.com/api/v1/payments/mpesa/callback",
                "mpesa_transaction_type": "CustomerPayBillOnline",
                "show_paybill_on_portal": True,
            },
        },
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["public"]["brand"] == "AutoBay Prestige"
    assert body["public"]["hero_headline"] == "Custom headline from admin"
    assert body["public"]["offers"][0]["code"] == "SPRING15"
    assert body["email"]["enabled"] is True
    assert body["email"]["password_set"] is True
    assert "password" not in body["email"]
    assert body["payments"]["mpesa_enabled"] is True
    assert body["payments"]["live_ready"] is True
    assert body["payments"]["consumer_secret_set"] is True
    assert body["payments"]["passkey_set"] is True
    assert "mpesa_consumer_secret" not in body["payments"]
    assert "mpesa_passkey" not in body["payments"]
    assert body["payments"]["bank_account_number"] == "0123456789"

    public_again = client.get("/api/v1/site/public")
    assert public_again.json()["brand"] == "AutoBay Prestige"
    assert public_again.json()["offers"][0]["title"] == "Spring service"
    assert public_again.json()["payment_info"]["mpesa_enabled"] is True
    assert public_again.json()["payment_info"]["mpesa_short_code"] == "174379"
    assert public_again.json()["payment_info"]["bank_enabled"] is True
