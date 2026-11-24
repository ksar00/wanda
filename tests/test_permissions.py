
from app import app


def test_admin_access_as_owner():
    client = app.test_client()

    response = client.post(
        "/login",
        json={
            "brugernavn": "ejer",
            "adgangskode": "Test1234!"
        }
    )

    token = response.json["token"]

    response = client.get(
        "/api/admin-test",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200


def test_admin_access_as_nurse():
    client = app.test_client()

    response = client.post(
        "/login",
        json={
            "brugernavn": "sygeplejerske",
            "adgangskode": "Sygeplejerske123!"
        }
    )

    token = response.json["token"]

    response = client.get(
        "/api/admin-test",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403


def test_access_without_token():
    client = app.test_client()

    response = client.get("/api/sensor/latest")

    assert response.status_code == 401

