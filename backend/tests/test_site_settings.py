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

    public_again = client.get("/api/v1/site/public")
    assert public_again.json()["brand"] == "AutoBay Prestige"
    assert public_again.json()["offers"][0]["title"] == "Spring service"
