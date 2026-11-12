from auth.login import check_login


def test_correct_login():
    user = check_login("ejer", "Test1234!")

    assert user is not None
    assert user["brugernavn"] == "ejer"


def test_wrong_password():
    user = check_login("ejer", "Forkert123!")

    assert user is None


def test_unknown_user():
    user = check_login("ukendt_bruger", "Test1234!")

    assert user is None
