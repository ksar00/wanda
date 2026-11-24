from app import app


def get_token(brugernavn, adgangskode):
    client = app.test_client()
    response = client.post(
        "/login",
        json={"brugernavn": brugernavn, "adgangskode": adgangskode}
    )
    return response.json["token"]


def get_database(brugernavn, adgangskode):
    client = app.test_client()
    token = get_token(brugernavn, adgangskode)
    return client.get(
        "/api/database",
        headers={"Authorization": f"Bearer {token}"}
    )


def test_admin_access_as_projektgruppe():
    response = get_database("projektgruppe", "Projektgruppe123!")

    assert response.status_code == 200


def test_admin_access_as_owner():
    response = get_database("ejer", "Test1234!")

    assert response.status_code == 403


def test_admin_access_as_nurse():
    response = get_database("sygeplejerske", "Sygeplejerske123!")

    assert response.status_code == 403


def test_access_without_token():
    client = app.test_client()

    response = client.get("/api/sensor/latest")

    assert response.status_code == 401